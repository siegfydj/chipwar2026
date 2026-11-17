import json

from chipwar import webapi as w


def j(s):
    return json.loads(s)


def test_web_bridge_plays_quarters_and_saves():
    r = j(w.new_game(5, "zh"))
    assert r["ok"] and r["state"]["date"] == "1987 Q1"
    for _ in range(12):
        st = r["state"]
        if st["pending_event"]:
            ch = [i for i, c in enumerate(st["pending_event"]["choices"]) if c["enabled"]][-1]
            r = j(w.resolve(ch))
            continue
        j(w.accept_all())
        r = j(w.next_quarter())
        assert r["ok"], r["error"]
    assert r["state"]["history"] and r["state"]["last_report"]
    text = w.save_json()
    r2 = j(w.load_json(text))
    assert r2["ok"] and r2["state"]["date"] == r["state"]["date"]


def test_web_bridge_can_recover_a_legacy_pending_event_without_choices():
    j(w.new_game(7, "zh"))
    w.G.pending_event = {
        "id": "legacy_no_choice",
        "title": "Legacy Event",
        "text": "Acknowledgement only",
    }

    blocked = j(w.next_quarter())
    assert blocked["ok"] is False
    assert blocked["state"]["pending_event"]["id"] == "legacy_no_choice"
    assert blocked["state"]["pending_event"]["choices"] == []

    recovered = j(w.resolve(-1))
    assert recovered["ok"] is True
    assert recovered["state"]["pending_event"] is None
    assert j(w.next_quarter())["ok"] is True


def test_web_bridge_reports_errors_and_lang_switch():
    j(w.new_game(1, "zh"))
    r = j(w.build_fab())             # 100億 fab with 125 cash is allowed; second one is not
    r = j(w.build_fab())
    assert not r["ok"] and r["error"]
    r = j(w.set_lang("en"))
    assert r["ok"] and r["state"]["lang"] == "en"
    assert j(w.load_json("not json"))["ok"] is False



def test_english_web_state_uses_english_company_and_technology_copy():
    r = j(w.new_game(11, "en", company="umc"))
    st = r["state"]
    assert st["lang"] == "en"
    assert st["company"]["name"] == "UMC"
    assert all(t["name"] == t["name_en"] for t in st["techs"] if not t.get("hidden"))
    assert st["traits"][0]["label"] == "Second-place handicap"
    assert "Second-place handicap" in st["traits"][0]["label"]


def test_english_web_errors_are_localized():
    j(w.new_game(1, "en", company="umc"))
    r = j(w.research(0))
    assert not r["ok"]
    assert "Invalid R&D investment" in r["error"]
    assert not any(chinese in r["error"] for chinese in "現金不足尚未掌握建廠")


def test_technology_fog_hides_identifiers_years_and_effects_until_revealed():
    r = j(w.new_game(19, "zh", company="tsmc"))
    st = r["state"]
    hidden = [t for t in st["techs"] if t.get("hidden")]
    visible = [t for t in st["techs"] if not t.get("hidden")]

    assert hidden
    assert visible
    assert all(set(t) == {"hidden", "kind"} for t in hidden)
    assert "2nm" not in json.dumps(hidden, ensure_ascii=False)

    # 2um is complete, so its child is revealed even though another prerequisite remains.
    frontier = next(t for t in visible if t["id"] == "1.5um")
    assert frontier["status"] == "locked"
    assert frontier["year"] == 1989
    assert "2um" in frontier["requires"]
    assert all(t["id"] in {x["id"] for x in visible} for t in st["research"]["targets"])
    assert all(t["status"] == "available" for t in st["research"]["targets"])


def test_english_fog_payload_does_not_reveal_hidden_technology_copy():
    st = j(w.new_game(23, "en", company="tsmc"))["state"]
    hidden = [t for t in st["techs"] if t.get("hidden")]
    visible = [t for t in st["techs"] if not t.get("hidden")]

    assert hidden
    assert all(set(t) == {"hidden", "kind"} for t in hidden)
    assert all(t["name"] == t["name_en"] for t in visible)


def test_t9_event_categories_use_stable_ids_and_support_event_artwork():
    assert w._event_category("taiwan_earthquake_921") == "disaster"
    assert w._event_category("rand_power_outage") == "disaster"
    assert w._event_category("921_earthquake") == "disaster"
    assert w._event_category("us_export_sanctions_2022") == "geopolitics"
    assert w._event_category("euv_lithography_breakthrough") == "technology"
    assert w._event_category("gf_drop_7nm") == "technology"
    assert w._event_category("2nm_mass_production") == "technology"
    assert w._event_category("nvidia_customer_order") == "customer"
    assert w._event_category("foundry_market_cycle") == "market"


def test_t9_web_state_exposes_ephemeral_automatic_meeting_result():
    j(w.new_game(31, "zh", company="tsmc"))
    summary = {"kind": "annual", "results": [{"client": "Test Client", "share": 0.72}]}
    w.LAST_MEETING = summary
    try:
        state = j(w.get_state())["state"]
        assert state["last_meeting"] == summary
    finally:
        w.LAST_MEETING = None


def test_t9_declining_an_offer_removes_only_that_offer_without_economic_side_effects():
    state = j(w.new_game(41, "zh", company="tsmc"))["state"]
    if state["pending_event"]:
        choice = next(i for i, item in enumerate(state["pending_event"]["choices"]) if item["enabled"])
        state = j(w.resolve(choice))["state"]
    assert state["offers"]
    target = state["offers"][0]
    cash_before = state["company"]["cash"]
    trust_before = state["company"]["trust"]
    count_before = len(state["offers"])
    result = j(w.decline_offer(0))
    assert result["ok"]
    assert result["result"] == target["client"]
    assert len(result["state"]["offers"]) == count_before - 1
    assert result["state"]["company"]["cash"] == cash_before
    assert result["state"]["company"]["trust"] == trust_before


def test_finance_rules_exposed_from_config_for_help_text():
    """T19 F0: the UI help text quotes these numbers; they must mirror config.json, not be hard-coded."""
    w.new_game(1, "zh", "normal", "tsmc")
    rules = w.state()["finance"]["rules"]
    cfg = w.G.cfg["finance"]
    for key in ("min_credit", "credit_ratio", "spread_base", "spread_per_leverage", "bank_term",
                "bond_term", "bond_min", "bond_ratio", "bond_discount", "emergency_rate_premium",
                "ipo_profitable_quarters", "ipo_max_fraction", "ipo_sentiment_boost",
                "secondary_max_fraction", "secondary_cooldown", "secondary_sentiment_hit",
                "offering_discount"):
        assert rules[key] == cfg[key], key
    assert rules["bankruptcy_negative_equity_quarters"] == w.G.cfg["end_states"]["bankruptcy_negative_equity_quarters"]
    assert rules["base_rate"] == round(w.G.market.base_rate, 4)
    assert "leverage" in rules
