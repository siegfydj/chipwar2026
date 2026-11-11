import json
from pathlib import Path

from chipwar.t5_data_lint import lint_fab_history, lint_litho, lint_market_history, lint_t5_data

DATA = Path(__file__).resolve().parents[1] / "chipwar" / "data"


def test_t5_data_lints_clean():
    assert lint_t5_data(DATA) == []


def test_market_history_covers_all_requested_years():
    doc = json.loads((DATA / "market_history.json").read_text(encoding="utf-8"))
    assert [x["year"] for x in doc["annual"]] == list(range(1987, 2031))
    assert all(x["period"] == ("projection" if x["year"] >= 2026 else "actual_or_historical_estimate") for x in doc["annual"])
    assert all(x["confidence"]["foundry_revenue_usd_b"] in {"high", "med", "low"} for x in doc["annual"])


def test_fab_history_covers_tsmc_years_and_keeps_unknowns_explicit():
    doc = json.loads((DATA / "fab_history.json").read_text(encoding="utf-8"))
    assert [x["year"] for x in doc["annual"]] == list(range(1987, 2026))
    assert doc["annual"][0]["capacity_k8eq_wafers_per_month"] == 3.721
    assert doc["annual"][1]["operating_fab_count"] is None
    assert doc["annual"][1]["data_status"]["operating_fab_count"] == "待查"
    assert len(doc["typical_new_fabs"]) == 10


def test_litho_corrections_and_share_metric_are_explicit():
    doc = json.loads((DATA / "litho.json").read_text(encoding="utf-8"))
    immersion = next(x for x in doc["tool_generations"] if x["id"] == "arf_immersion")
    high_na = next(x for x in doc["tool_generations"] if x["id"] == "high_na_exe")
    assert immersion["first_commercial_year"] == 2004
    assert "XT:1250i" in immersion["first_shipment_note"]
    assert "Intel" in high_na["first_shipment_note"] and "Oregon" in high_na["first_shipment_note"]
    for supplier in doc["suppliers"]:
        assert all(x["metric"] in {"revenue", "units"} for x in supplier["share_snapshots"])


def test_litho_market_share_keeps_unknowns_explicit():
    doc = json.loads((DATA / "litho.json").read_text(encoding="utf-8"))
    assert "not forced to sum to 100%" in doc["share_definition"]
    for supplier in doc["suppliers"]:
        for share in supplier["share_snapshots"]:
            if share["share_pct"] is None:
                assert share["data_status"] == "待查"
                assert share["confidence"] == "low"
            else:
                assert 0 <= share["share_pct"] <= 100
            assert share["confidence"] in {"high", "med", "low"}
            assert share["basis"]


def test_fab_count_unknowns_are_not_filled_by_capacity_proxy():
    doc = json.loads((DATA / "fab_history.json").read_text(encoding="utf-8"))
    rows = {r["year"]: r for r in doc["annual"]}
    assert rows[1999]["operating_fab_count"] is None
    assert rows[1999]["data_status"]["operating_fab_count"] == "待查"
    assert rows[2025]["operating_fab_count"] == 16
    assert rows[2025]["capacity_qualifier"] == ">"


def test_litho_observed_shipment_counts_have_per_vendor_confidence():
    doc = json.loads((DATA / "litho.json").read_text(encoding="utf-8"))
    for generation in doc["tool_generations"]:
        for observation in generation["observed_shipments"]:
            assert set(observation["units"]) == {"asml", "nikon", "canon"}
            assert set(observation["confidence_by_vendor"]) == {"asml", "nikon", "canon"}
            assert all(observation["basis_by_vendor"].get(k) for k in ("asml", "nikon", "canon"))
            for vendor, value in observation["units"].items():
                if value is None:
                    assert observation["data_status_by_vendor"][vendor] == "待查"
                else:
                    assert value >= 0
