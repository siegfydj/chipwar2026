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
    assert all(t["name"] == t["name_en"] for t in st["techs"])
    assert st["traits"][0]["label"] == "Second-place handicap"
    assert "Second-place handicap" in st["traits"][0]["label"]


def test_english_web_errors_are_localized():
    j(w.new_game(1, "en", company="umc"))
    r = j(w.build_fab())
    assert not r["ok"]
    assert "not been unlocked" in r["error"] or "insufficient cash" in r["error"]
    assert not any(chinese in r["error"] for chinese in "現金不足尚未掌握建廠")
