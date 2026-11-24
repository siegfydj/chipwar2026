"""The overnight measurement tools must be deterministic and independent of workers and shards."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import night_event_ablation as abl  # noqa: E402
import night_matrix as nm  # noqa: E402
import simulate  # noqa: E402


def _read(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_shards_partition_the_job_list():
    jobs = nm.build_jobs(["tsmc", "umc"], ["none", "mid"], ["competent"], [1, 2, 3], [])
    shards = [jobs[i::3] for i in range(3)]
    assert sorted(j for s in shards for j in s) == sorted(jobs)
    assert len(jobs) == 12


def test_parameter_grid_makes_one_variant_per_value_combination():
    specs = [nm.sweep.parse("config.rd_early_penalty_per_year=0.2,0.3")]
    jobs = nm.build_jobs(["tsmc"], ["none"], ["competent"], [1], specs)
    assert len(jobs) == 2
    assert {nm.variant_label(j[0]) for j in jobs} == {"config.rd_early_penalty_per_year=0.2",
                                                      "config.rd_early_penalty_per_year=0.3"}


def test_row_matches_a_direct_simulation_and_does_not_leak_overrides():
    job = ((), "tsmc", "mid", "competent", 3)
    row = nm.run_job(job)
    direct = simulate.run(3, False, "competent", "normal", "tsmc", "mid")
    assert row["outcome"] == direct["outcome"] and row["year"] == direct["year"]
    assert round(direct["mcap"], 2) == row["mcap"]
    # an override must change the run only while it is active
    before = nm.run_job(((), "tsmc", "none", "competent", 3))
    nm.run_job(((("config.json", ["rd_early_penalty_per_year"], 0.0),), "tsmc", "none", "competent", 3))
    assert nm.run_job(((), "tsmc", "none", "competent", 3)) == before


def test_worker_count_does_not_change_the_csv(tmp_path):
    common = ["--seeds", "1-2", "--companies", "tsmc,umc", "--offsets", "none,mid", "--policies", "competent"]
    one, two = tmp_path / "one.csv", tmp_path / "two.csv"
    assert nm.main(["run", "--out", str(one), "--workers", "1", *common]) == 0
    assert nm.main(["run", "--out", str(two), "--workers", "2", *common]) == 0
    assert _read(one) == _read(two) and len(_read(one)) == 8


def test_sharded_run_adds_up_to_the_full_run(tmp_path):
    common = ["--seeds", "1-3", "--companies", "tsmc", "--offsets", "none", "--policies", "competent,spam", "--workers", "1"]
    full = tmp_path / "full.csv"
    nm.main(["run", "--out", str(full), *common])
    parts = []
    for i in (1, 2):
        path = tmp_path / f"part{i}.csv"
        nm.main(["run", "--out", str(path), "--shard", f"{i}/2", *common])
        parts += _read(path)
    key = lambda r: (r["policy"], int(r["seed"]))  # noqa: E731
    assert sorted(parts, key=key) == sorted(_read(full), key=key)


def test_summary_counts_failures_by_kind():
    rows = [
        {"variant": "base", "policy": "competent", "offset": "mid", "company": "tsmc", "outcome": "term", "year": "2030 Q4", "mcap": "100"},
        {"variant": "base", "policy": "competent", "offset": "mid", "company": "tsmc", "outcome": "bankruptcy", "year": "2012 Q2", "mcap": "0"},
        {"variant": "base", "policy": "competent", "offset": "mid", "company": "tsmc", "outcome": "delisting", "year": "2014 Q1", "mcap": "0"},
        {"variant": "base", "policy": "competent", "offset": "mid", "company": "tsmc", "outcome": "term", "year": "2030 Q4", "mcap": "300"},
    ]
    text = nm.summarize(rows)
    assert "| base | competent | mid | tsmc | 4 | 2 | 50% | 1 | 1 | 0 | 2013 | 200 |" in text


def test_ablation_variants_cover_both_groups_and_all_matches_plain_run():
    ids = abl.variant_ids("mid", "tsmc")
    assert ids[:2] == ["__all__", "__none__"]
    assert any(v.startswith("fixed:") for v in ids) and any(v.startswith("window:") for v in ids)
    row = abl.run_one(("__all__", 2, "mid", "tsmc", "competent", True))
    direct = simulate.run(2, False, "competent", "normal", "tsmc", "mid")
    assert (row["outcome"], row["year"]) == (direct["outcome"], direct["year"])


def test_ablation_restores_the_scenario_hooks():
    from chipwar import scenario
    before = (scenario.with_events, scenario.with_nodes)
    abl.run_one(("__none__", 1, "mid", "tsmc", "competent", False))
    assert (scenario.with_events, scenario.with_nodes) == before


def test_ablation_summary_reports_difference_to_none():
    rows = [
        {"variant": "__none__", "outcome": "term"}, {"variant": "__none__", "outcome": "term"},
        {"variant": "fixed:x", "outcome": "bankruptcy"}, {"variant": "fixed:x", "outcome": "term"},
    ]
    assert "| fixed:x | 2 | 1 | 50% | +50 |" in abl.summarize(rows)
