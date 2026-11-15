import json

from chipwar import SemiconductorEngine
from chipwar.engine import DATA_DIR
from chipwar.lint import lint_translation


def events():
    return json.loads((DATA_DIR / "events.json").read_text(encoding="utf-8"))


def test_english_events_are_applied_with_fallback():
    g = SemiconductorEngine(seed=1, lang="en")
    by_id = {e["id"]: e for e in g.event_defs}
    assert by_id["intel_audit"]["title"] == "Intel Quality Audit"
    assert by_id["intel_audit"]["choices"][0]["label"].startswith("Heavy QA upgrade")
    # effects untouched by localisation
    zh = {e["id"]: e for e in events()}
    assert by_id["intel_audit"]["choices"][0]["effects"] == zh["intel_audit"]["choices"][0]["effects"]


def test_shipped_translations_pass_lint():
    tr = json.loads((DATA_DIR / "events_en.json").read_text(encoding="utf-8"))
    errors, _ = lint_translation(events(), tr)
    assert errors == []


def test_translation_lint_catches_bad_cost_unknown_id_and_choice_count():
    tr = {
        "ai_cowos_boom": {"title": "x", "text": "x", "choices": [
            {"label": "Urgent CoWoS capacity blitz (-NT$80.0B)", "result": ""},   # real: NT$60B
            {"label": "Maintain", "result": ""}]},
        "2nm_rd_push": {"title": "x", "text": "x", "choices": []},
        "intel_audit": {"title": "x", "text": "x", "choices": [{"label": "only one", "result": ""}]},
    }
    errors, _ = lint_translation(events(), tr)
    text = " ".join(errors)
    assert "NT$80.0B" in text and "unknown event id '2nm_rd_push'" in text and "1 translated choices" in text


def test_engine_status_messages_are_translated_without_changing_chinese():
    from chipwar.i18n import message

    zh = "研發突破！1.5um 製程開發完成，可以建廠量產"
    assert message(zh, "zh") == zh
    assert message(zh, "en") == (
        "R&D breakthrough! The 1.5um process node is ready for fab construction and mass production."
    )
    assert message("現金不足，緊急融資 12.5 億（高利率）", "en") == (
        "Cash shortfall: emergency financing of NT$12.5 hundred million at a high interest rate."
    )


def test_engine_log_uses_english_for_english_games():
    g = SemiconductorEngine(seed=7, lang="en")
    g.log("現金不足，緊急融資 12.5 億（高利率）")
    assert "Cash shortfall" in g.messages[-1]
    assert "現金不足" not in g.messages[-1]


def test_all_technology_tree_entries_have_english_descriptions():
    techs = json.loads((DATA_DIR / "tech_tree.json").read_text(encoding="utf-8"))
    assert len(techs) == 48
    assert all(t.get("name_en") and t.get("desc_en") for t in techs)


def test_finance_errors_are_translated():
    from chipwar.i18n import message

    assert message("借款金額必須大於 0", "en") == "Loan amount must be greater than zero."
    assert message("銀行授信額度不足（剩餘 12.5 億）", "en") == (
        "Insufficient bank credit (12.5 hundred million remaining)."
    )


def test_every_shipped_event_has_an_english_translation():
    tr = json.loads((DATA_DIR / "events_en.json").read_text(encoding="utf-8"))
    source = events()
    assert set(e["id"] for e in source) == set(tr)
    assert all(tr[e["id"]].get("title") and tr[e["id"]].get("text") for e in source)
    assert all(len(tr[e["id"]].get("choices", [])) == len(e.get("choices", [])) for e in source)


def test_all_companies_and_traits_have_english_copy():
    companies = json.loads((DATA_DIR / "companies.json").read_text(encoding="utf-8"))
    assert all(c.get("name_en") and c.get("desc_en") and c.get("strength_en") and c.get("weakness_en") for c in companies)
    assert all(t.get("label_en") and t.get("desc_en") for c in companies for t in c.get("traits", []))


def test_localize_supports_events_without_choices():
    from chipwar.i18n import localize

    source = [{"id": "boom", "title": "中文標題", "text": "中文內容"}]
    translated = {"boom": {"title": "English title", "text": "English text"}}
    result = localize(source, translated)
    assert result[0]["title"] == "English title"
    assert result[0]["text"] == "English text"


def test_save_load_errors_follow_the_active_language():
    from chipwar import webapi

    webapi.new_game(seed=11, lang="en")
    english = json.loads(webapi.load_json("{"))
    assert english["ok"] is False
    assert english["error"].startswith("Failed to load save:")

    webapi.new_game(seed=11, lang="zh")
    chinese = json.loads(webapi.load_json("{"))
    assert chinese["ok"] is False
    assert chinese["error"].startswith("讀檔失敗：")
