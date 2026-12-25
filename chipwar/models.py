"""Data models for chipwar2026.

Units (used everywhere):
    money          億 (NT$100M)
    capacity       K wafers / month
    wafer volume   K wafers (per quarter)
    wafer price    萬 (NT$10k) per wafer
    shares         億股 (100M shares);  share price = 元 (億 / 億股)
    rates          annual, decimal (0.07 = 7%)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class TechNode:
    name: str             # "2um", "7nm" ...
    year: int             # historical volume-production year
    rd_cost: float        # 億, research cost at the historical year
    fab_cost: float       # 億, one standard fab
    fab_capacity: int     # K wafers/month of one standard fab
    base_yield: float     # yield when a fab starts production
    wafer_price: float    # 萬/wafer at launch (erodes over time)
    build_quarters: int = 4


@dataclass
class KeyFigure:
    name: str
    role: str
    bonus_type: str       # yield_boost | customer_trust | rd_speed
    value: float          # multiplier (1.2 = +20%)
    salary: float = 2.5   # 億 / quarter


@dataclass
class Fab:
    name: str
    node: str
    capacity: int         # K wafers/month
    yield_rate: float
    cost: float           # original capex, 億
    book_value: float     # after depreciation, 億
    quarters_to_complete: int = 0

    @property
    def operational(self) -> bool:
        return self.quarters_to_complete <= 0

    @property
    def quarterly_output(self) -> float:
        """Good wafers per quarter (K)."""
        return self.capacity * 3 * self.yield_rate if self.operational else 0.0


@dataclass
class Contract:
    client_name: str
    tech_node: str
    wafers_per_quarter: float   # K wafers the client takes each quarter
    price_per_wafer: float      # 萬, fixed at signing
    quarters_left: int
    shortfalls: int = 0         # quarters this contract was short-delivered
    battle: Optional[dict] = None   # order_battle.py: open/done card duel on a contested offer (None = none)


@dataclass
class Loan:
    kind: str             # "bank" (amortizing) | "bond" (bullet) | "emergency"
    principal: float      # outstanding, 億
    rate: float           # annual
    quarters_left: int
    # T19 F1b (all optional, defaults keep old saves and delegated loans unchanged)
    collateral_fab: Optional[str] = None     # name of the pledged fab
    covenants: Dict[str, float] = field(default_factory=dict)   # {"min_cash": 億, "capex_cap": 億}
    covenant_strikes: int = 0
    violation_t: int = -1                    # quarter index of the last breach (one strike per quarter)
    accelerated: bool = False


@dataclass
class Company:
    name: str
    cash: float
    trust: float                          # customer trust 0..100
    shares_total: float                   # 億股
    player_shares: float                  # 億股 held by the player's camp
    fabs: List[Fab] = field(default_factory=list)
    staff: List[KeyFigure] = field(default_factory=list)
    contracts: List[Contract] = field(default_factory=list)
    loans: List[Loan] = field(default_factory=list)
    unlocked_nodes: List[str] = field(default_factory=list)
    rd_progress: Dict[str, float] = field(default_factory=dict)
    relations: Dict[str, float] = field(default_factory=dict)   # client name -> 0..100
    banned_until: Dict[str, int] = field(default_factory=dict)  # client name -> quarter index t
    company_id: str = "tsmc"
    researched: List[str] = field(default_factory=list)         # tech ids (data/tech_tree.json)
    tech_yield: float = 0.0       # base-yield bonus for new fabs (tech effects + company bonus)
    tech_price: float = 1.0       # price multiplier on the leading node
    fab_cost_mult: float = 1.0
    rd_cost_mult: float = 1.0     # event effect company.rd_cost_mult (config event_rd_effects)
    rd_team: List[dict] = field(default_factory=list)        # hired R&D engineers (rd_team.py)
    recruit_pool: List[dict] = field(default_factory=list)   # this quarter's 3 candidates (rd_team.py)
    process_data: float = 0.0     # 製程數據 (rd_materials.py)
    codev: int = 0                # 客戶共同開發 tokens (rd_materials.py)
    tuning: Optional[dict] = None # open/finished 調機 minigame (rd_materials.py)
    res: Dict[str, float] = field(default_factory=dict)            # R-035 resource stock (rd_resources.py)
    res_progress: Dict[str, Dict[str, int]] = field(default_factory=dict)   # tech id -> committed units
    res_bought: Dict[str, int] = field(default_factory=dict)       # units bought this quarter ("e_" = emergency)
    traits: List[dict] = field(default_factory=list)   # company handicaps/perks (traits.py)
    capacity_mult: float = 1.0
    listed: bool = False
    share_price: float = 0.0
    last_offering_t: Optional[int] = None
    tech_capability_experience: Dict[str, float] = field(default_factory=dict)
    licensed: Dict[str, dict] = field(default_factory=dict)   # T18: tech_id -> {from, t, price, multiplier}

    @property
    def debt(self) -> float:
        return sum(l.principal for l in self.loans)

    @property
    def stake(self) -> float:
        return self.player_shares / self.shares_total if self.shares_total else 0.0

    @property
    def best_node(self) -> str:
        return self.unlocked_nodes[-1]

    def bonus(self, bonus_type: str) -> float:
        m = 1.0
        for s in self.staff:
            if s.bonus_type == bonus_type:
                m *= s.value
        return m


@dataclass
class Market:
    base_rate: float = 0.07     # annual policy/benchmark rate
    demand_mult: float = 1.0    # scales contract volumes and spot sales
    price_mult: float = 1.0     # scales wafer prices
    sentiment: float = 1.0      # scales stock valuation


@dataclass
class Modifier:
    """A temporary effect that is reverted when it expires."""
    path: str
    op: str                     # add | mul
    value: float
    quarters_left: int
    source: str = ""
