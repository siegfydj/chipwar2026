"""Guards against the 'just keep building fabs' exploit (alpha-tester feedback)."""
import importlib.util
import pathlib
import statistics

spec = importlib.util.spec_from_file_location(
    "sim", pathlib.Path(__file__).parents[1] / "tools" / "simulate.py")
sim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sim)


def test_spam_building_loses_to_competent_play():
    seeds = range(1, 6)
    good = [sim.run(s, False, "competent") for s in seeds]
    spam = [sim.run(s, False, "spam") for s in seeds]
    assert statistics.median(r["mcap"] for r in spam) < 0.1 * statistics.median(r["mcap"] for r in good)
    assert sum(r["bankrupt"] for r in spam) >= 3
