import copy

import pytest

from chipwar import SemiconductorEngine
from chipwar import finance
from chipwar.save import from_dict, to_dict
from chipwar.lint import lint_end_states


def game():
    g = SemiconductorEngine(seed=17)
    g.event_defs = []
    g.pending_event = None
    return g


def evaluate(g, market_cap=None):
    cap = finance.update_valuation(g) if market_cap is None else market_cap
    g._evaluate_end_states({"market_cap": cap})


def test_negative_equity_has_zero_market_value_and_four_quarter_liquidation():
    g = game()
    assets = sum(f.book_value for f in g.player.fabs)
    g.player.cash = g.player.debt - assets - 1
    assert finance.book_equity(g) < 0
    assert finance.update_valuation(g) == 0
    assert g.player.share_price == 0

    for elapsed in (1, 2, 3):
        evaluate(g, 0)
        assert g.game_over is None
        assert g.end_state_warning["kind"] == "negative_equity"
        assert g.end_state_warning["quarters_remaining"] == 4 - elapsed
    evaluate(g, 0)
    assert g.end_state_result["kind"] == "bankruptcy"
    assert "破產清算" in g.game_over


def test_listed_company_gets_first_quarter_warning_then_delists_after_four_quarters():
    g = game()
    g.player.listed = True
    g.player.share_price = 0.5
    for elapsed in (1, 2, 3):
        evaluate(g, 40)
        assert g.game_over is None
        assert g.end_state_warning["kind"] == "delisting"
        assert g.end_state_warning["quarters_remaining"] == 4 - elapsed
    evaluate(g, 40)
    assert g.end_state_result["kind"] == "delisting"
    assert "股票下市" in g.game_over


def test_acquisition_uses_estimated_strongest_rival_and_four_quarter_streak():
    g = game()
    g.year = 2025
    g.player.listed = True
    g.player.player_shares = g.player.shares_total * 0.20
    rival = next(r for r in g.rivals if r.active(g.year))
    rival.node = g.player.best_node
    estimate = finance.strongest_rival_market_value(g)
    assert estimate and estimate["market_cap"] > 0
    cap = estimate["market_cap"] * 0.05 - 1
    g.player.share_price = cap / g.player.shares_total
    for elapsed in (1, 2, 3):
        evaluate(g, cap)
        assert g.game_over is None
        assert g.end_state_warning["kind"] == "acquisition"
        assert g.end_state_warning["quarters_remaining"] == 4 - elapsed
    evaluate(g, cap)
    assert g.end_state_result["kind"] == "acquisition"
    assert "併購" in g.game_over


def test_recovering_financial_condition_clears_warning_and_streak():
    g = game()
    assets = sum(f.book_value for f in g.player.fabs)
    g.player.cash = g.player.debt - assets - 1
    evaluate(g, 0)
    assert g.end_state_warning
    g.player.cash = 500
    evaluate(g, 500)
    assert g.end_state_warning is None
    assert g._end_state_streaks["negative_equity"] == 0


def test_disabled_end_states_preserve_legacy_valuation_floor_and_no_warnings():
    g = game()
    g.cfg["end_states"]["enabled"] = False
    assets = sum(f.book_value for f in g.player.fabs)
    g.player.cash = g.player.debt - assets - 1
    cap = finance.update_valuation(g)
    assert cap == 1.0
    assert g.player.share_price == pytest.approx(1.0 / g.player.shares_total)
    evaluate(g, cap)
    assert g.end_state_warning is None
    assert g.game_over is None
    assert g._end_state_streaks["negative_equity"] == 0


def test_end_state_streaks_and_warning_survive_save_round_trip():
    g = game()
    assets = sum(f.book_value for f in g.player.fabs)
    g.player.cash = g.player.debt - assets - 1
    evaluate(g, 0)
    payload = to_dict(g)
    restored = from_dict(copy.deepcopy(payload))
    assert restored._end_state_streaks == g._end_state_streaks
    assert restored.end_state_warning == g.end_state_warning
    assert restored.end_state_result == g.end_state_result


def test_v3_save_loads_with_clean_end_state_defaults():
    g = game()
    payload = to_dict(g)
    payload["version"] = 3
    payload.pop("end_state_streaks")
    payload.pop("end_state_warning")
    payload.pop("end_state_result")
    restored = from_dict(payload)
    assert restored._end_state_streaks == {
        "negative_equity": 0, "delisting": 0, "acquisition": 0
    }
    assert restored.end_state_warning is None
    assert restored.end_state_result is None

def test_end_state_configuration_passes_lint():
    g = game()
    assert lint_end_states(g.cfg) == []


def test_existing_liquidity_bankruptcy_is_not_mislabelled_as_negative_equity():
    g = game()
    g.game_over = "公司破產"
    evaluate(g, 0)
    assert g.end_state_result["kind"] == "bankruptcy"
    assert "銀行拒絕緊急融資" in g.end_state_result["reason"]
    assert "連續 4 季為負" not in g.end_state_result["reason"]

def test_end_state_messages_use_configured_thresholds_in_both_languages():
    g = game()
    cfg = g.cfg["end_states"]
    cfg["bankruptcy_negative_equity_quarters"] = 3
    cfg["delisting_quarters"] = 2
    cfg["acquisition_quarters"] = 5
    cfg["acquisition_market_cap_ratio"] = 0.10
    rival = {"name": "Rival Foundry", "market_cap": 1000.0}

    assert "連續 3 季" in g._end_state_terminal_text("bankruptcy", -1, 0, 0, 0.2, rival)
    assert "連續 2 季" in g._end_state_terminal_text("delisting", 1, 40, 0.5, 0.8, rival)
    acquisition_zh = g._end_state_terminal_text("acquisition", 1, 40, 0.5, 0.2, rival)
    assert "10%" in acquisition_zh
    assert "連續 5 季" in acquisition_zh
    warning_zh = g._end_state_warning_text("acquisition", 1, 4, 1, 40, 0.5, 0.2, rival)
    assert "10%" in warning_zh

    g.lang = "en"
    assert "3 consecutive quarters" in g._end_state_terminal_text("bankruptcy", -1, 0, 0, 0.2, rival)
    assert "2 consecutive quarters" in g._end_state_terminal_text("delisting", 1, 40, 0.5, 0.8, rival)
    acquisition_en = g._end_state_terminal_text("acquisition", 1, 40, 0.5, 0.2, rival)
    assert "10%" in acquisition_en
    assert "5 consecutive quarters" in acquisition_en
    warning_en = g._end_state_warning_text("acquisition", 1, 4, 1, 40, 0.5, 0.2, rival)
    assert "10%" in warning_en
