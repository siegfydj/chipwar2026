"""R-030 step 2: the events axis (dated events move with the offset; texts follow the moved date)."""
import importlib.util
import json
import pathlib
import shutil

import pytest

from chipwar import events as ev, scenario
from chipwar.engine import DATA_DIR, SemiconductorEngine, load_json
from chipwar.event_links_lint import YEAR_RE, lint_event_links
from chipwar.finance import ActionError
from chipwar.save import from_dict, to_dict

EVENTS = load_json("events.json")
LINKS = scenario.load_event_links()
COMPANIES = load_json("companies.json")
CFG = load_json("config.json")
BASE, END = CFG["start_year"], CFG["end_year"]
LIMIT = {"small": 2, "mid": 4, "big": 8}
ORIGINAL = {e["id"]: (e["trigger"]["year"] - BASE) * 4 + e["trigger"]["quarter"] - 1
            for e in EVENTS if "year" in e["trigger"]}
GOLDEN = json.loads((pathlib.Path(__file__).parent / "golden_event_texts.json").read_text(encoding="utf-8"))

_spec = importlib.util.spec_from_file_location(
    "sim", pathlib.Path(__file__).parents[1] / "tools" / "simulate.py")
sim = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sim)


def _schedule(seed, level, company):
    cdef = next(c for c in COMPANIES if c["id"] == company)
    world = scenario.make_world(seed, level)
    return scenario.schedule_events(world, EVENTS, LINKS, company, cdef["start_year"], BASE, END)


def _visible(company):
    return {e["id"] for e in EVENTS if not (e.get("only_company") and e["only_company"] != company)
            and company not in e.get("exclude_company", [])}


# --- offset none: the historical data, word for word ---------------------------------------------------------

@pytest.mark.parametrize("lang", ["zh", "en"])
def test_offset_none_reads_exactly_as_before_and_keeps_every_date(lang):
    g = SemiconductorEngine(seed=1, lang=lang)
    assert g.world.axes == {}
    assert {e["id"]: [e["title"], e["text"]] for e in g.event_defs} == GOLDEN[lang]
    assert [e["trigger"] for e in g.event_defs] == [e["trigger"] for e in EVENTS]


# --- the schedule rules, for every company and level ---------------------------------------------------------

@pytest.mark.parametrize("level", ["small", "mid", "big"])
@pytest.mark.parametrize("company", [c["id"] for c in COMPANIES])
def test_schedule_obeys_every_rule(company, level):
    cdef = next(c for c in COMPANIES if c["id"] == company)
    t_start, t_end = (cdef["start_year"] - BASE) * 4, (END - BASE) * 4 + 3
    limit = LIMIT[level]
    bound = set(LINKS["node_bound"])
    for seed in range(60):
        placed, windows, fallbacks = _schedule(seed, level, company)
        assert fallbacks == 0
        assert len(set(placed.values())) == len(placed), "two dated events share a quarter"
        visible = _visible(company)
        # exactly the dated events this company can see and that are not history before its start
        assert set(placed) == {i for i, t in ORIGINAL.items() if i in visible and t >= t_start}
        for i, t in placed.items():
            assert t_start <= t <= t_end
            assert abs(t - ORIGINAL[i]) <= limit
            if ORIGINAL[i] == t_start or i in bound:
                assert t == ORIGINAL[i], f"{i} must not move"
        for a, b in LINKS["order"]:
            if a in placed and b in placed:
                assert placed[a] < placed[b], f"{a} -> {b} reversed (seed {seed})"
            if a in placed and b in windows:
                assert windows[b][0] > placed[a], f"{a} -> {b} window starts too early (seed {seed})"
        for i, (lo, hi) in windows.items():
            assert t_start <= lo <= hi <= t_end


def test_events_before_the_company_starts_are_history_and_not_scheduled():
    placed, windows, _ = _schedule(3, "mid", "samsung")                # starts 2005
    assert "tsmc_founded" not in placed and "immersion_litho" not in placed and "dotcom_bust" not in placed
    assert min(placed.values()) >= (2005 - BASE) * 4
    assert "65nm_competition" in placed                                 # 2005 Q3, node-bound: stays


def test_the_opening_event_does_not_move():
    for seed in range(40):
        for level in ("small", "mid", "big"):
            assert _schedule(seed, level, "tsmc")[0]["tsmc_founded"] == 0
            smic = _schedule(seed, level, "smic")[0]                    # SMIC opens in 2000 Q1 with this event
            assert smic["umc_five_in_one"] == (2000 - BASE) * 4


EVENT_LIMIT = {lv: min(LIMIT[lv], CFG["history_offset"].get("event_time_quarters", LIMIT)[lv]) for lv in LIMIT}


def test_draws_cover_both_directions_and_stay_inside_the_level():
    # free events move at most history_offset.event_time_quarters (never more than the level's time_quarters)
    for level, limit in EVENT_LIMIT.items():
        assert limit <= LIMIT[level]
        deltas = {_schedule(s, level, "tsmc")[0]["copper_lowk"] - ORIGINAL["copper_lowk"] for s in range(1000)}
        assert min(deltas) < 0 < max(deltas) and 0 in deltas
        assert max(abs(d) for d in deltas) <= limit
        assert {-limit, limit} <= deltas                                # the extremes are reachable


def test_same_seed_and_level_give_the_same_dates_and_other_seeds_differ():
    a = _schedule(11, "mid", "tsmc")
    assert a == _schedule(11, "mid", "tsmc")
    assert any(_schedule(s, "mid", "tsmc")[0] != a[0] for s in range(12, 20))
    assert SemiconductorEngine(seed=11, offset="mid").world == SemiconductorEngine(seed=11, offset="mid").world


def test_one_events_draw_does_not_depend_on_the_other_events_or_the_company():
    world = scenario.make_world(5, "mid")
    u = scenario._event_unit(world, "copper_lowk")
    assert u == scenario._event_unit(scenario.make_world(5, "mid"), "copper_lowk")
    assert u != scenario._event_unit(scenario.make_world(6, "mid"), "copper_lowk")
    assert u != scenario._event_unit(world, "sars_outbreak")


# --- the engine really fires each event once, at its moved quarter -----------------------------------------------

@pytest.mark.parametrize("company", ["tsmc", "umc", "smic"])
@pytest.mark.parametrize("level", ["mid", "big"])
def test_every_scheduled_event_fires_once_at_its_moved_quarter(company, level):
    for seed in (1, 2, 3):
        g = SemiconductorEngine(seed=seed, company=company, offset=level)
        axis = g.world.axes["events"]["fixed"]
        # the game has already opened: an event dated in the opening quarter has fired during construction
        fired = {i: axis[i] for i in g.fired_events if i in axis}
        assert all(v == [g.year, 1] for v in fired.values())
        for year in range(g.year, END + 1):
            for quarter in (1, 2, 3, 4):
                g.year, g.quarter = year, quarter
                e = ev.roll_event(g)
                if e is not None:
                    g.fired_events.add(e["id"])
                    if "year" in e["trigger"]:
                        assert e["id"] not in fired
                        fired[e["id"]] = [year, quarter]
        assert fired == axis, "an event was lost, or fired at a quarter other than the one saved in the world"


# --- texts follow the moved date -------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", ["zh", "en"])
@pytest.mark.parametrize("level", ["small", "mid", "big"])
def test_moved_events_show_the_moved_date_and_no_other_year(lang, level):
    for seed in (1, 2, 3, 4):
        g = SemiconductorEngine(seed=seed, lang=lang, offset=level)
        axis = g.world.axes["events"]
        by = {e["id"]: e for e in g.event_defs}
        base = {e["id"]: e for e in g._event_base}
        for eid, e in by.items():
            assert scenario.DATE_TOKEN not in e["title"] + e["text"]
            tokens = [f for f in ("title", "text") if scenario.DATE_TOKEN in base[eid][f]]
            if eid in axis["fixed"]:
                y, q = axis["fixed"][eid]
                want = {y}
                label = scenario._date_label(lang, y, q)
            elif eid in axis["window"]:
                lo, hi = axis["window"][eid]
                want = set(range(BASE + lo // 4, BASE + hi // 4 + 1))
                label = scenario._window_label(lang, BASE + lo // 4, BASE + hi // 4)
            else:
                continue
            for f in tokens:
                assert label in e[f]
            shown = {int(y) for f in ("title", "text") for y in YEAR_RE.findall(e[f])}
            assert shown <= want, f"{eid} shows a year it was not moved to: {shown} vs {want}"
        assert "921" not in by["921_earthquake"]["title"]


def test_the_921_title_is_named_after_the_moved_year_and_quarter():
    g = SemiconductorEngine(seed=5, offset="mid")
    y, q = g.world.axes["events"]["fixed"]["921_earthquake"]
    title = {e["id"]: e for e in g.event_defs}["921_earthquake"]["title"]
    assert title == f"{y}年第{'一二三四'[q - 1]}季大地震衝擊"
    en = {e["id"]: e for e in SemiconductorEngine(seed=5, lang="en", offset="mid").event_defs}["921_earthquake"]
    assert en["title"] == f"Q{q} {y} Earthquake Impact"


def test_a_year_window_event_shows_its_moved_window():
    g = SemiconductorEngine(seed=5, offset="mid")
    lo, hi = g.world.axes["events"]["window"]["japan_germany_fabs"]
    tr = {e["id"]: e for e in g.event_defs}["japan_germany_fabs"]["trigger"]
    assert (tr["t_min"], tr["t_max"]) == (lo, hi)
    assert (tr["year_min"], tr["year_max"]) == (BASE + lo // 4, BASE + hi // 4)


def test_window_events_are_only_eligible_inside_the_moved_window():
    g = SemiconductorEngine(seed=2, offset="big")
    e = {x["id"]: x for x in g.event_defs}["spec_cpo_photonics"]
    lo, hi = e["trigger"]["t_min"], e["trigger"]["t_max"]
    for t in range(0, (END - BASE) * 4 + 4):
        g.year, g.quarter = BASE + t // 4, t % 4 + 1
        assert ev.is_eligible(g, e) == (lo <= t <= hi)


# --- save and load ----------------------------------------------------------------------------------------------------

def test_a_saved_game_keeps_its_dates_and_does_not_recompute_them():
    g = SemiconductorEngine(seed=4, offset="mid")
    d = json.loads(json.dumps(to_dict(g)))
    g2 = from_dict(d)
    assert g2.event_defs == g.event_defs
    d["world"]["axes"]["events"]["fixed"]["copper_lowk"] = [2001, 1]       # the saved world is the truth
    by = {e["id"]: e for e in from_dict(d).event_defs}
    assert by["copper_lowk"]["trigger"]["year"] == 2001 and by["copper_lowk"]["trigger"]["quarter"] == 1
    assert "2001年第一季" in by["copper_lowk"]["text"]


def test_a_pending_moved_event_survives_save_and_load():
    g = SemiconductorEngine(seed=3, offset="mid")
    for _ in range(80):
        if g.pending_event or g.game_over:
            break
        g.pending_meeting, g.offers = None, []
        g.step_quarter()
    assert g.pending_event, "no event with a choice came up"
    g2 = from_dict(json.loads(json.dumps(to_dict(g))))
    assert g2.pending_event["id"] == g.pending_event["id"]
    assert g2.pending_event["title"] == g.pending_event["title"] and g2.pending_event["text"] == g.pending_event["text"]


def test_a_world_from_step_1_without_an_events_axis_keeps_the_original_dates_and_words():
    g = SemiconductorEngine(seed=4, offset="mid")
    d = json.loads(json.dumps(to_dict(g)))
    d["world"]["axes"] = {}
    g2 = from_dict(d)
    assert [e["trigger"] for e in g2.event_defs] == [e["trigger"] for e in EVENTS]
    assert {e["id"]: [e["title"], e["text"]] for e in g2.event_defs} == GOLDEN["zh"]


@pytest.mark.parametrize("bad", [
    [],                                                                    # not an object
    {"fixed": [], "window": {}},                                           # part is not an object
    {"fixed": {"copper_lowk": [2001]}, "window": {}},                      # wrong length
    {"fixed": {"copper_lowk": [2001, 5]}, "window": {}},                   # quarter 5
    {"fixed": {"copper_lowk": [2001.5, 1]}, "window": {}},                 # not integers
    {"fixed": {"copper_lowk": [True, 1]}, "window": {}},                   # bool is not an integer here
    {"fixed": {}, "window": {"rand_power_outage": [9, 3]}},                # window runs backwards
    {"fixed": {}, "window": {"rand_power_outage": [1]}},                   # wrong length
    {"fixed": {}, "window": {}, "extra": {}},                              # unknown part
])
def test_a_malformed_events_axis_is_rejected_on_load(bad):
    d = json.loads(json.dumps(to_dict(SemiconductorEngine(seed=4, offset="mid"))))
    d["world"]["axes"]["events"] = bad
    with pytest.raises(ActionError) as err:
        from_dict(d)
    assert err.value.code == "save_invalid"


# --- whole games ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("level", ["small", "mid", "big"])
def test_whole_games_finish_at_every_level(level):
    for seed in (1, 2):
        r = sim.run(seed, False, "competent", offset=level)
        assert r["end"] is not None or r["year"]


# --- data checks (chipwar.lint) ---------------------------------------------------------------------------------------

def test_shipped_event_dates_and_links_pass_the_lint():
    assert lint_event_links(DATA_DIR) == []


def _data_copy(tmp_path):
    for name in ("events.json", "events_en.json", "tech_nodes.json", "event_links.json", "competitors.json"):
        shutil.copy(DATA_DIR / name, tmp_path / name)
    return tmp_path


def _by_id(events, eid):
    return next(e for e in events if e["id"] == eid)


def _edit(path, fn):
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


@pytest.mark.parametrize("name, edit, expect", [
    ("event_links.json", lambda d: d["order"].append(["no_such_event", "dotcom_bust"]), "unknown event id"),
    ("event_links.json", lambda d: d["order"].append(["dotcom_bust", "dotcom_boom_2000"]), "not in that order"),
    ("event_links.json", lambda d: d["order"].append(["dotcom_boom_2000", "dotcom_bust"]), "duplicate order pair"),
    ("event_links.json", lambda d: d["order"].extend([["copper_lowk", "sars_outbreak"], ["sars_outbreak", "copper_lowk"]]), "cycle"),
    ("event_links.json", lambda d: d["order"].append(["rand_power_outage", "dotcom_bust"]), "must be a dated"),
    ("event_links.json", lambda d: d["order"].append(["dotcom_boom_2000", "fab_contamination"]), "dated or windowed"),
    ("event_links.json", lambda d: d["node_bound"].update({"copper_lowk": {"nodes": ["1nm"], "kind": "narrative"}}), "unknown node"),
    ("event_links.json", lambda d: d["node_bound"].update({"copper_lowk": {"nodes": ["7nm"], "kind": "maybe"}}), "'kind'"),
    ("event_links.json", lambda d: d["node_bound"].update({"nope": {"nodes": ["7nm"], "kind": "narrative"}}), "unknown event id"),
    ("event_links.json", lambda d: d["node_bound"].update({"copper_lowk": {"nodes": ["7nm"], "kind": "narrative", "rival": "nobody"}}), "unknown rival"),
    ("events.json", lambda d: _by_id(d, "dram_slump").update({"text": "1990年全球記憶體價格崩盤"}), "names a fixed date"),
    ("events.json", lambda d: _by_id(d, "dram_slump").pop("date_text"), "date_text.text is missing"),
    ("events.json", lambda d: _by_id(d, "dram_slump").update({"date_text": {"text": "1990年代初期", "title": "x"}}), "date_text.title given"),
    ("events.json", lambda d: _by_id(d, "dram_slump").update({"text": "{date}{date}崩盤"}), "exactly once"),
    ("events.json", lambda d: _by_id(d, "dram_slump")["choices"][0].update({"label": "{date}加碼"}), "only allowed in title or text"),
    ("events.json", lambda d: _by_id(d, "fab_contamination").update({"text": "{date}汙染"}), "no date to follow"),
    ("events_en.json", lambda d: d["dram_slump"].update({"text": "In 1990 prices fell."}), "names a fixed date"),
    ("events_en.json", lambda d: d["921_earthquake"].update({"title": "921 Earthquake"}), "names a fixed date"),
])
def test_the_lint_catches_broken_dates_and_links(tmp_path, name, edit, expect):
    data = _data_copy(tmp_path)
    _edit(data / name, edit)
    errors = lint_event_links(data)
    assert any(expect in e for e in errors), errors
