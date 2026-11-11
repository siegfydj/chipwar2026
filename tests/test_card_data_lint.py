import json
from pathlib import Path

from chipwar.card_data_lint import (
    lint_battles, lint_cards, lint_card_data_files, lint_committees,
)

DATA = Path(__file__).parents[1] / "chipwar" / "data"


def test_shipped_card_negotiation_data_passes_lint():
    assert lint_card_data_files(DATA) == []


def test_cards_reject_bad_ap_and_missing_rival_references():
    cards = [{
        "id": "bad", "name_zh": "錯誤", "name_en": "Bad", "side": "rival",
        "category": "price", "ap": 4, "effects": [{"criterion": "price", "value": 8}],
        "cost": {"cash": 0, "margin_pct": 0, "reserve_capacity_pct": 0, "penalty_risk": "none"},
        "requires": {"tech": None, "company_type": "any", "min_relationship": 0},
        "real_basis_zh": "採購報價實務", "flavor_zh": "測試", "confidence": "med",
        "rivals": ["not_a_rival"],
    }]
    errors = " ".join(lint_cards(cards, set(), {"umc"}))
    assert "ap must be 1..3" in errors
    assert "effect value must be 1..5" in errors
    assert "unknown rival id" in errors


def test_committee_weights_must_sum_to_100():
    committee = [{
        "customer": "Apple", "eras": [[2014, 2030]],
        "weights": {"price": 10, "tech": 30, "yield": 20, "capacity": 20, "trust": 15, "ecosystem": 4},
        "special_zh": "測試", "confidence": "high",
    }]
    assert any("summing to 100" in e for e in lint_committees(committee, {"Apple"}))


def test_order_battles_require_basis_and_valid_participants():
    battles = [{
        "id": "case", "year": 2020, "customer": "nvidia", "product_zh": "GPU",
        "contenders": ["unknown"], "winner": "unknown", "deciding_factors": ["price"],
        "what_happened_zh": "測試", "lessons_zh": "測試", "confidence": "high", "basis": "待查",
    }]
    errors = " ".join(lint_battles(battles, {"tsmc"}, {"umc"}))
    assert "invalid contender id" in errors
    assert "basis must be an https source URL" in errors
