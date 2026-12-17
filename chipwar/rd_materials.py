"""R&D materials beyond talent (owner 2026-12-02, design doc "研發素材"): bonus only, never required.

Off unless config "rd_materials".enabled.

製程數據 (process data, player.process_data): earned from mass production every quarter
(data_per_quarter x utilization) and from the 調機 (tool tuning) minigame played after each node
breakthrough. Each point cuts the R&D cost of the next *node* tech by pct_per_data, up to max_data
points; the stock is used up when a node is completed.

客戶共同開發 (co-development, player.codev): a big win in an order battle against a leading-edge
client. Each token adds codev_progress x cost of free progress the next time you invest in a node
(capped at max_codev tokens), i.e. the node finishes earlier.

調機 minigame (player.tuning): three knobs (exposure, etch, temperature), hidden targets, a few test
runs, each run says too high / too low / right for every knob. Solving it in 1-2 runs gives
reward_fast data, 3-4 runs reward_slow, failing gives nothing; AI resolve gives reward_auto. A tuning
left open at the end of the quarter is AI-resolved.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List

from .finance import ActionError

if TYPE_CHECKING:
    from .engine import SemiconductorEngine

KNOBS = ("exposure", "etch", "temp")


def cfg(eng: "SemiconductorEngine") -> dict:
    return eng.cfg.get("rd_materials") or {}


def enabled(eng: "SemiconductorEngine") -> bool:
    return bool(cfg(eng).get("enabled", False))


def _max_data(eng) -> float:
    return float(cfg(eng).get("max_data", 4))


def add_data(eng: "SemiconductorEngine", amount: float):
    co = eng.player
    co.process_data = round(min(_max_data(eng), co.process_data + amount), 2)


def tech_cost_mult(eng: "SemiconductorEngine", tid: str) -> float:
    if not enabled(eng) or eng.techs.techs[tid]["kind"] != "node":
        return 1.0
    return 1.0 - cfg(eng).get("pct_per_data", 0.05) * min(_max_data(eng), getattr(eng.player, "process_data", 0.0))


def quarter_end(eng: "SemiconductorEngine", utilization: float):
    if enabled(eng) and any(f.operational for f in eng.player.fabs):
        add_data(eng, cfg(eng).get("data_per_quarter", 0.2) * max(0.0, min(1.0, utilization)))


def codev_bonus(eng: "SemiconductorEngine", tid: str) -> float:
    """Free progress for investing in a node tech; uses up the tokens. Called by engine.research."""
    co = eng.player
    if not enabled(eng) or not co.codev or eng.techs.techs[tid]["kind"] != "node":
        return 0.0
    bonus = cfg(eng).get("codev_progress", 0.10) * co.codev * eng.tech_cost(tid)
    eng.log(f"客戶共同開發：{co.codev} 份成果投入 {tid}，研發進度 +{bonus:.1f} 億")
    co.codev = 0
    return bonus


def add_codev(eng: "SemiconductorEngine", client_name: str):
    co = eng.player
    if enabled(eng) and co.codev < int(cfg(eng).get("max_codev", 2)):
        co.codev += 1
        eng.log(f"客戶共同開發：{client_name} 願意一起開發下一代製程")


# ------------------------------------------------------------------ 調機 minigame
def on_node_done(eng: "SemiconductorEngine", tid: str):
    """A node breakthrough: the process data is used up and a tuning session opens."""
    if not enabled(eng):
        return
    co, c, rng = eng.player, cfg(eng), eng.rng
    co.process_data = 0.0
    i = eng.node_order.index(tid) if tid in eng.node_order else 0
    steps = int(c.get("steps_late", 7) if i >= c.get("late_node_index", 10) else c.get("steps", 5))
    co.tuning = {"node": tid, "steps": steps, "target": [rng.randrange(steps) for _ in KNOBS],
                 "tries": [], "max_tries": int(c.get("max_tries", 4)), "status": "open", "reward": None}


def _open(eng) -> dict:
    t = eng.player.tuning
    if not t or t.get("status") != "open":
        raise ActionError("tuning_not_open")
    return t


def _finish(eng, t: dict, reward: float, auto: bool):
    t["status"], t["reward"], t["auto"] = "done", reward, auto
    add_data(eng, reward)
    eng.log(f"調機{'（AI 代打）' if auto else ''}：{t['node']} 製程數據 +{reward:g}")


def tune(eng: "SemiconductorEngine", values: List[int]) -> dict:
    t = _open(eng)
    if len(values) != len(KNOBS) or any(not 0 <= int(v) < t["steps"] for v in values):
        raise ActionError("tuning_bad_values", {"steps": t["steps"]})
    hints = [0 if int(v) == g else (1 if int(v) > g else -1) for v, g in zip(values, t["target"])]
    t["tries"].append({"values": [int(v) for v in values], "hints": hints})
    c, n = cfg(eng), len(t["tries"])
    if not any(hints):
        _finish(eng, t, c.get("reward_fast", 4) if n <= 2 else c.get("reward_slow", 2), False)
    elif n >= t["max_tries"]:
        _finish(eng, t, 0.0, False)
    return view(eng)


def auto(eng: "SemiconductorEngine") -> dict:
    t = _open(eng)
    _finish(eng, t, cfg(eng).get("reward_auto", 1.5), True)
    return view(eng)


def quarter_start(eng: "SemiconductorEngine"):
    """An open tuning is AI-resolved when the quarter turns; a finished one is cleared."""
    t = getattr(eng.player, "tuning", None)
    if not t:
        return
    if t.get("status") == "open":
        auto(eng)
    else:
        eng.player.tuning = None


def view(eng: "SemiconductorEngine") -> dict:
    co, c = eng.player, cfg(eng)
    t = co.tuning
    tv = None
    if t:
        tv = {k: t[k] for k in ("node", "steps", "tries", "max_tries", "status", "reward")}
        if t["status"] != "open":
            tv["target"] = t["target"]
    return {"enabled": enabled(eng), "data": co.process_data, "max_data": _max_data(eng),
            "node_cut": round(c.get("pct_per_data", 0.05) * min(_max_data(eng), co.process_data), 3),
            "codev": co.codev, "max_codev": int(c.get("max_codev", 2)),
            "codev_progress": c.get("codev_progress", 0.10), "tuning": tv}
