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
    assert (immersion["pilot_year"], immersion["hvm_year"]) == (2004, 2007)
    assert "XT:1250i" in immersion["first_shipment_note"]
    assert (high_na["pilot_year"], high_na["hvm_year"]) == (2023, None)
    krf = next(x for x in doc["tool_generations"] if x["id"] == "krf")
    euv = next(x for x in doc["tool_generations"] if x["id"] == "euv_nxe")
    assert (krf["pilot_year"], krf["hvm_year"]) == (1991, 1996)
    assert (euv["pilot_year"], euv["hvm_year"]) == (2010, 2018)
    assert "Intel" in high_na["first_shipment_note"] and "December 2023" in high_na["first_shipment_note"]
    assert all("first_commercial_year" not in x for x in doc["tool_generations"])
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


def test_global_leading_node_share_is_estimated_for_every_year_with_method_and_range():
    doc = json.loads((DATA / "market_history.json").read_text(encoding="utf-8"))
    rows = doc["annual"]
    assert all(row["leading_node_share"] is not None for row in rows)
    assert [row["year"] for row in rows] == list(range(1987, 2031))
    for row in rows:
        value = row["leading_node_share"]
        low, high = row["leading_node_share_range"]
        assert 0 <= low <= value <= high <= 1
        assert len(row["leading_node_pair"]) == 2
        assert row["leading_node_share_method"] in {
            "weighted_tsmc_proxy", "historical_interpolation", "scenario_projection"
        }
        assert row["leading_node_share_note"]
        assert row["confidence"]["leading_node_share"] in {"high", "med", "low"}
        assert row["data_status"]["leading_node_share"] != "待查"


def test_weighted_global_node_share_formula_and_public_anchor_values():
    doc = json.loads((DATA / "market_history.json").read_text(encoding="utf-8"))
    rows = {row["year"]: row for row in doc["annual"]}
    for year in (2005, 2006, 2010, 2012, 2014, 2015, 2016, 2017, 2018, 2020, 2021, 2022, 2023, 2024, 2025):
        row = rows[year]
        assert row["leading_node_share_method"] == "weighted_tsmc_proxy"
        inputs = row["leading_node_share_inputs"]
        mix = inputs["tsmc_top_two_nodes_mix_pct"]["value"]
        tsmc = inputs["tsmc_global_foundry_share_pct"]["value"]
        peer = inputs["other_foundries_increment_percentage_points"]["value"]
        assert abs(mix * tsmc / 10000 + peer / 100 - row["leading_node_share"]) < 0.001
        assert all(inputs[k]["basis"] and inputs[k]["confidence"] in {"high", "med", "low"} for k in inputs)
    assert rows[2015]["leading_node_pair"] == ["16nm", "20nm"]
    assert rows[2015]["leading_node_share"] == 0.132
    assert rows[2016]["leading_node_pair"] == ["10nm", "16/20nm"]
    assert rows[2016]["leading_node_share"] == 0.1918
    assert rows[2024]["leading_node_share"] == 0.3556
    assert rows[2024]["leading_node_share"] > 0.30
    assert rows[2025]["leading_node_share"] < rows[2024]["leading_node_share"]


def test_future_leading_node_share_is_scenario_not_historical_claim():
    doc = json.loads((DATA / "market_history.json").read_text(encoding="utf-8"))
    future = [row for row in doc["annual"] if row["year"] >= 2026]
    assert all(row["leading_node_share_method"] == "scenario_projection" for row in future)
    assert all(row["data_status"]["leading_node_share"] == "scenario_projection" for row in future)
