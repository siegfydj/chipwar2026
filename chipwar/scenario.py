"""R-030 world specification: which version of history a game runs on.

A ``WorldSpec`` is generated once when a game starts, from the game seed and the chosen offset level,
and is stored whole in the save file (it is never regenerated on load, so a later rebalance of the
level table cannot change a running game). It is frozen: the mode and level are locked for the life
of the game.

Step 1 (this module) is plumbing only. ``axes`` is empty and nothing is shifted yet; the event,
rival-entry / tech-node, people and economy axes are filled in by later R-030 steps. At offset
"none" the spec is the unshifted historical data, so a game is bit-identical to one played without
this module. Everything here draws from its own RNG, never from ``eng.rng`` (see HISTORY_MODE_FX.md
section 4.3 and PR-016).
"""
from __future__ import annotations

import copy
import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

DATA_DIR = Path(__file__).parent / "data"

MODES = ("history",)                      # "fictional" arrives with R-031
LEVELS = ("none", "small", "mid", "big")
DEFAULT_MODE = "history"
DEFAULT_LEVEL = "none"                    # engine default; the new-game screen defaults to "mid" (owner 2026-11-24)


def _level_table() -> dict:
    cfg = json.loads((DATA_DIR / "config.json").read_text(encoding="utf-8"))
    return cfg["history_offset"]


@dataclass(frozen=True)
class WorldSpec:
    mode: str
    offset: str
    seed: int
    time_quarters: int                    # largest shift of any dated item, in quarters (resolved from config at start)
    value_pct: float                      # largest relative swing of any value (FX, market, ability)
    axes: Dict[str, dict] = field(default_factory=dict)   # filled by later R-030 steps; empty at offset "none"

    def to_dict(self) -> dict:
        return {"mode": self.mode, "offset": self.offset, "seed": self.seed,
                "time_quarters": self.time_quarters, "value_pct": self.value_pct,
                "axes": copy.deepcopy(self.axes)}

    @classmethod
    def from_dict(cls, d: object) -> "WorldSpec":
        """Rebuild a spec from a save. Raises ValueError for any malformed or inconsistent shape."""
        if not isinstance(d, dict):
            raise ValueError("world must be an object")
        mode, offset = d.get("mode"), d.get("offset")
        if mode not in MODES:
            raise ValueError(f"unknown world mode {mode!r}")
        if offset not in LEVELS:
            raise ValueError(f"unknown offset level {offset!r}")
        seed, tq, vp, axes = d.get("seed"), d.get("time_quarters"), d.get("value_pct"), d.get("axes")
        if type(seed) is not int:
            raise ValueError("world.seed must be an integer")
        if type(tq) is not int or tq < 0:
            raise ValueError("world.time_quarters must be a non-negative integer")
        if isinstance(vp, bool) or not isinstance(vp, (int, float)) or vp < 0:
            raise ValueError("world.value_pct must be a non-negative number")
        if not isinstance(axes, dict):
            raise ValueError("world.axes must be an object")
        if offset == "none" and (tq != 0 or vp != 0 or axes):
            raise ValueError("offset 'none' cannot carry shifts")
        return cls(mode=mode, offset=offset, seed=seed, time_quarters=tq, value_pct=float(vp),
                   axes=copy.deepcopy(axes))


def make_world(seed: Optional[int] = None, offset: str = DEFAULT_LEVEL, mode: str = DEFAULT_MODE) -> WorldSpec:
    """Create the spec for a new game. Never draws from the engine RNG."""
    if mode not in MODES:
        raise ValueError(f"unknown world mode '{mode}'")
    if offset not in LEVELS:
        raise ValueError(f"unknown offset level '{offset}'")
    if seed is None:
        seed = random.SystemRandom().randrange(2 ** 31)
    lv = _level_table()[offset]
    return WorldSpec(mode=mode, offset=offset, seed=int(seed),
                     time_quarters=int(lv["time_quarters"]), value_pct=float(lv["value_pct"]), axes={})


def axis_rng(world: WorldSpec, axis: str) -> random.Random:
    """An RNG private to one axis of one world: same seed and axis always give the same stream, and
    axes do not disturb each other or the engine RNG."""
    return random.Random(f"world:{world.seed}:{axis}")
