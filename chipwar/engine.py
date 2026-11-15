"""Core turn-based simulation. Pure logic: no printing, no input().

UI layers (cli.py, a future web UI) call the action methods, then step_quarter().
All tunable numbers live in data/*.json.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, List, Optional

from . import competitors as comp
from . import events as ev
from . import traits as tr
from . import i18n
from . import market as mkt
from . import negotiation as nego
from . import finance
from . import techtree as tt
from .finance import ActionError
from .models import Company, Contract, Fab, KeyFigure, Market, Modifier, TechNode

DATA_DIR = Path(__file__).parent / "data"


def load_json(name: str):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


class SemiconductorEngine:
    def __init__(self, player_name: Optional[str] = None, seed: Optional[int] = None, lang: str = "zh",
                 difficulty: str = "normal", company: str = "tsmc"):
        self.rng = random.Random(seed)
        self.cfg: dict = load_json("config.json")
        self.tech_hardware: dict = load_json("tech_hardware.json")
        self.rd_tech_data: Dict[str, dict] = {row["id"]: row for row in self.tech_hardware.get("techs", [])}
        self.tech_time_cfg: dict = self.cfg.get("tech_time", {})
        self.tech_time_enabled = bool(self.tech_time_cfg.get("enabled", False))
        self.market_cfg: dict = load_json("market.json")
        presets = load_json("difficulty.json")
        if difficulty not in presets or difficulty.startswith("_"):
            raise ValueError(f"unknown difficulty '{difficulty}'")
        self.difficulty = difficulty
        self.diff: dict = presets[difficulty]
        nodes = sorted(load_json("tech_nodes.json"), key=lambda d: d["year"])
        self.tech_tree: Dict[str, TechNode] = {d["name"]: TechNode(**d) for d in nodes}
        self.node_order: List[str] = list(self.tech_tree)
        self.techs = tt.TechTree(load_json("tech_tree.json"), self.node_order,
                                 {n: d.rd_cost for n, d in self.tech_tree.items()})
        self.companies: Dict[str, dict] = {c["id"]: c for c in load_json("companies.json")}
        if company not in self.companies:
            raise ValueError(f"unknown company '{company}'")
        self.company = company
        cdef = self.companies[company]
        self.clients: List[dict] = load_json("clients.json")
        self.lang = lang
        self.event_defs: List[dict] = i18n.localize(load_json("events.json"), i18n.load(lang))
        comp_data = load_json("competitors.json")
        self.comp_cfg: dict = comp_data["settings"]
        self.rivals: List[comp.Rival] = [r for r in comp.load_rivals(comp_data) if r.id != company]
        if company != "tsmc":
            tsr = self.comp_cfg["tsmc_rival"]
            self.rivals.insert(0, comp.Rival(id="tsmc", name=tsr["name"], enter_year=self.cfg["start_year"],
                                             strength=tsr["strength"], price_aggr=tsr["price_aggr"],
                                             timeline={n: d.year for n, d in self.tech_tree.items()}))

        self.year, self.quarter = cdef["start_year"], 1
        self.market = Market(base_rate=self.cfg["base_rate"])
        self.modifiers: List[Modifier] = []
        self.fired_events: set = set()
        self.pending_event: Optional[dict] = None
        self.pending_meeting: Optional[dict] = None   # card negotiation (negotiation.py), JSON state
        self.allocations: Dict[str, dict] = {}        # client -> allocation from the last meeting
        self.meeting_log: List[dict] = []             # summaries of the last 8 meetings
        self.offers: List[Contract] = []
        self.history: List[dict] = []
        self.messages: List[str] = []
        self.game_over: Optional[str] = None
        self._q_rd = 0.0
        self._q_rd_by_tech: Dict[str, float] = {}
        self._rd_cost_by_tech: Dict[str, float] = {}
        self._distress = 0
        self.market_history = {r["year"]: r for r in load_json("market_history.json")["annual"]}
        self._end_state_streaks = {"negative_equity": 0, "delisting": 0, "acquisition": 0}
        self.end_state_warning: Optional[dict] = None
        self.end_state_result: Optional[dict] = None
        self.battle: dict = {"won": 0, "lost": {}}     # this quarter's offer contest

        s = self.cfg["start"]
        researched = self.techs.with_closure(cdef["starting_techs"] + [cdef["first_fab_node"]]
                                             + cdef.get("starting_fabs", []))
        staff = s["staff"] if company == "tsmc" else [self.cfg["generic_staff"]]
        self.player = Company(
            name=player_name or cdef["name_zh"], cash=cdef["cash"] * self.diff["start_cash_mult"],
            trust=cdef["trust"], shares_total=s["shares"], player_shares=s["shares"] * s["player_stake"],
            unlocked_nodes=[n for n in self.node_order if n in researched],
            staff=[KeyFigure(**k) for k in staff], company_id=company, listed=cdef.get("listed", False),
            researched=[t for t in self.techs.order if t in researched],
        )
        self.player.traits = [dict(t) for t in cdef.get("traits", [])]
        tr.apply_start(self)
        for tid in self.player.researched:
            tt.apply_effect(self, tid, initial=True)
        b = cdef.get("bonus") or {}
        if b.get("type") == "trust_bonus":
            self.player.trust = min(100.0, self.player.trust + b["value"])
        elif b.get("type") == "yield_bonus":
            self.player.tech_yield += b["value"]
        elif b.get("type") == "price_mult":
            self.player.tech_price *= b["value"]
        elif b.get("type") == "fab_cost_mult":
            self.player.fab_cost_mult *= b["value"]
        elif b.get("type") == "capacity_mult":
            self.player.capacity_mult *= b["value"]
        for i, node in enumerate(cdef.get("starting_fabs") or [cdef["first_fab_node"]]):
            n = self.tech_tree[node]
            self.player.fabs.append(Fab(f"Fab {i + 1}", node, round(n.fab_capacity * self.player.capacity_mult),
                                        self._base_yield(n), n.fab_cost, n.fab_cost))
        if company == "tsmc":
            for c in s["contracts"]:
                self.player.contracts.append(Contract(**c))
        else:                       # a generic opening order from a mature customer active that year
            node = cdef["first_fab_node"]
            pool = [c for c in self.clients if c["from"] <= self.year <= c.get("to", 9999)
                    and c["tier"] == "mature"] or self.clients
            n = self.tech_tree[node]
            self.player.contracts.append(Contract(
                pool[0]["name"], node, round(n.fab_capacity * 3 * n.base_yield * s["opening_order_share"], 1),
                round(self.wafer_price(node), 2), 4))
        finance.update_valuation(self)
        self._begin_quarter()

    # ------------------------------------------------------------------ helpers
    @property
    def t(self) -> int:
        return (self.year - self.cfg["start_year"]) * 4 + self.quarter - 1

    @property
    def date(self) -> str:
        return f"{self.year} Q{self.quarter}"

    def log(self, msg: str):
        self.messages.append(f"[{self.date}] {i18n.message(msg, self.lang)}")

    def add_modifier(self, path: str, op: str, value: float, quarters: int, source: str = ""):
        ev._apply(self, path, op, value)
        self.modifiers.append(Modifier(path, op, value, quarters, source))

    def wafer_price(self, node: str) -> float:
        """Current market price (萬/wafer): launch price eroding with node age; the player's leading
        node earns the tech-tree price premium (FinFET, EUV, packaging ...)."""
        n = self.tech_tree[node]
        age_q = max(0, (self.year - n.year) * 4 + self.quarter - 1)
        erosion = max(self.cfg["price_floor"], (1 - self.cfg["price_erosion_per_quarter"]) ** age_q)
        prem = min(self.cfg["tech_price_cap"], self.player.tech_price) if node == self.player.best_node else 1.0
        return (n.wafer_price * erosion * self.market.price_mult * comp.price_factor(self, node) * prem
                * tr.mult(self, "price_mult"))

    def _base_yield(self, n: TechNode) -> float:
        return min(self.cfg["yield_cap"], n.base_yield + self.player.tech_yield)

    def next_research_node(self) -> Optional[str]:
        i = self.node_order.index(self.player.best_node) + 1
        return self.node_order[i] if i < len(self.node_order) else None

    def tech_cost(self, tid: str) -> float:
        """R&D cost of a tech now. Researching ahead of history costs more; following later is cheaper."""
        c = self.cfg
        base = self.techs.base_cost(tid, c)
        tyear = self.techs.techs[tid]["year"]
        base *= tr.rd_cost_mult(self, tyear)
        years = tyear - self.year
        if years > 0:
            return base * (1 + c["rd_early_penalty_per_year"] * years)
        return base * max(c["rd_late_floor"], 1 - c["rd_late_discount_per_year"] * -years)

    effective_rd_cost = tech_cost          # backwards-compatible name (node ids are tech ids)

    def research_project_limit(self) -> int:
        """Maximum concurrent projects; T10 research-skill bonuses are not active yet."""
        return max(1, int(self.tech_time_cfg.get("max_parallel_projects", 2)))

    def _rd_min_quarters(self, tid: str) -> int:
        return max(1, int(self.rd_tech_data.get(tid, {}).get("min_rd_quarters", 1)))

    def rd_project_cost(self, tid: str) -> float:
        """Stable effective cost for an active project; otherwise the current quoted cost."""
        return float(self._rd_cost_by_tech.get(tid, self.tech_cost(tid)))

    def research_progress_limit(self, tid: str) -> float:
        """Quarterly cap in effective progress units (億), not cash spent."""
        if not self.tech_time_enabled:
            return float("inf")
        return self.rd_project_cost(tid) / self._rd_min_quarters(tid)

    def research_budget_limit(self, tid: str) -> float:
        """Remaining cash investable this quarter without exceeding the effective progress cap."""
        remaining = max(0.0, self.rd_project_cost(tid) - self.player.rd_progress.get(tid, 0.0))
        speed = max(1e-9, self.player.bonus("rd_speed"))
        if not self.tech_time_enabled:
            return remaining / speed
        quarter_left = max(0.0, self.research_progress_limit(tid) - self._q_rd_by_tech.get(tid, 0.0))
        return min(remaining, quarter_left) / speed

    def _prerequisite_ready_for_predevelopment(self, tid: str) -> bool:
        if tid in self.player.researched:
            return True
        threshold = float(self.tech_time_cfg.get("predevelopment_start_fraction", 0.6))
        cost = self.rd_project_cost(tid)
        return cost > 0 and self.player.rd_progress.get(tid, 0.0) / cost >= threshold - 1e-9

    def research_targets(self) -> List[str]:
        """Targets that may be started or continued under the configured R&D-time rules."""
        if not self.tech_time_enabled:
            return tt.available(self)
        done, banned = set(self.player.researched), tr.banned_techs(self)
        active = set(self.player.rd_progress)
        free_slots = max(0, self.research_project_limit() - len(active))
        targets = []
        for tid in self.techs.order:
            if tid in done or tid in banned:
                continue
            requires = self.techs.techs[tid].get("requires", [])
            if not all(self._prerequisite_ready_for_predevelopment(req) for req in requires):
                continue
            if tid in active:
                if self.player.rd_progress.get(tid, 0.0) < self.rd_project_cost(tid) - 1e-6:
                    targets.append(tid)
            elif free_slots > 0:
                targets.append(tid)
        return targets

    def suggested_target(self) -> Optional[str]:
        if not self.tech_time_enabled:
            return tt.suggested_target(self)
        investable = [tid for tid in self.research_targets() if self.research_budget_limit(tid) > 1e-9]
        if not investable:
            return None
        nxt = self.next_research_node()
        path = (self.techs.closure(nxt) | {nxt}) if nxt else set()
        active = [tid for tid in investable if tid in self.player.rd_progress]
        if active:
            return min(active, key=lambda tid: (tid not in path, self.rd_project_cost(tid)))
        return min(investable, key=lambda tid: (tid not in path, self.tech_cost(tid)))

    def capacity_by_node(self) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for f in self.player.fabs:
            if f.operational:
                out[f.node] = out.get(f.node, 0.0) + f.quarterly_output
        return out

    def committed_by_node(self) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for c in self.player.contracts:
            out[c.tech_node] = out.get(c.tech_node, 0.0) + c.wafers_per_quarter
        return out

    # ------------------------------------------------------------------ actions
    def _require_no_event(self):
        if self.game_over:
            raise ActionError(f"遊戲已結束：{self.game_over}")
        if self.pending_event:
            raise ActionError("請先處理當前事件")

    def research(self, amount: float, target: Optional[str] = None) -> bool:
        """Invest in a research target. Phase B caps effective progress, not cash."""
        self._require_no_event()
        target = target or self.suggested_target()
        if target is None:
            raise ActionError("沒有可研發的技術")
        if not self.tech_time_enabled:
            if target not in self.research_targets():
                missing = [r for r in self.techs.techs.get(target, {}).get("requires", [])
                           if r not in self.player.researched]
                raise ActionError(f"尚未滿足前置技術：{'、'.join(missing)}" if missing else "無法研發此技術")
            if amount <= 0 or amount > self.player.cash + 1e-9:
                raise ActionError("研發金額無效或現金不足")
            prog = self.player.rd_progress
            need = max(0.0, self.tech_cost(target) - prog.get(target, 0.0)) / self.player.bonus("rd_speed")
            amount = min(amount, need + 1e-9)
            self.player.cash -= amount
            self._q_rd += amount
            prog[target] = prog.get(target, 0.0) + amount * self.player.bonus("rd_speed")
            return self._check_unlock()

        targets = self.research_targets()
        if target not in targets:
            if target in self.player.rd_progress and self.player.rd_progress[target] >= self.rd_project_cost(target) - 1e-6:
                raise ActionError("研發進度已滿，等待前置技術完成")
            if target not in self.player.rd_progress and len(self.player.rd_progress) >= self.research_project_limit():
                raise ActionError(f"同時研發專案已達上限（{self.research_project_limit()}）")
            missing = [r for r in self.techs.techs.get(target, {}).get("requires", [])
                       if not self._prerequisite_ready_for_predevelopment(r)]
            if missing:
                raise ActionError(f"前置技術尚未達預研門檻：{'、'.join(missing)}")
            raise ActionError("無法研發此技術")
        if amount <= 0:
            raise ActionError("研發金額無效或現金不足")
        # Cap validation precedes cash validation so stale repeated calls get the cap message.
        budget_left = self.research_budget_limit(target)
        if budget_left <= 1e-9:
            raise ActionError("本季此研發專案已達投入上限")
        if amount > self.player.cash + 1e-9:
            raise ActionError("研發金額無效或現金不足")
        if target not in self.player.rd_progress:
            self._rd_cost_by_tech[target] = self.tech_cost(target)
        speed = max(1e-9, self.player.bonus("rd_speed"))
        amount = min(amount, budget_left, self.player.cash)
        progress_added = amount * speed
        if amount <= 1e-9 or progress_added <= 1e-9:
            raise ActionError("本季此研發專案已達投入上限")
        self.player.cash -= amount
        self._q_rd += amount
        self.player.rd_progress[target] = self.player.rd_progress.get(target, 0.0) + progress_added
        self._q_rd_by_tech[target] = self._q_rd_by_tech.get(target, 0.0) + progress_added
        return self._check_unlock()

    def _unlock_research_project(self, tid: str):
        co = self.player
        co.researched.append(tid)
        co.rd_progress.pop(tid, None)
        self._rd_cost_by_tech.pop(tid, None)
        tt.apply_effect(self, tid)
        tech = self.techs.techs[tid]
        if tech["kind"] == "node":
            co.unlocked_nodes.append(tid)
            co.unlocked_nodes.sort(key=self.node_order.index)
            self.log(f"研發突破！{tid} 製程開發完成，可以建廠量產")
        else:
            self.log(f"研發完成：{tech.get('name_en', tech['name_zh']) if self.lang == 'en' else tech['name_zh']}")

    def _check_unlock(self) -> bool:
        co = self.player
        if not self.tech_time_enabled:
            done = False
            for tid in list(co.rd_progress):
                if tid in co.researched or tid not in self.techs.techs:
                    continue
                if co.rd_progress[tid] >= self.tech_cost(tid) - 1e-6 and tid in self.research_targets():
                    self._unlock_research_project(tid)
                    done = True
            return done
        done = False
        # Predevelopment may reach 100%; unlock only after all prerequisites are researched.
        while True:
            unlocked = False
            available = set(tt.available(self))
            for tid in list(co.rd_progress):
                if tid in co.researched or tid not in available:
                    continue
                if co.rd_progress[tid] >= self.rd_project_cost(tid) - 1e-6:
                    self._unlock_research_project(tid)
                    done = unlocked = True
            if not unlocked:
                break
        return done

    def build_fab(self, node: Optional[str] = None) -> Fab:
        self._require_no_event()
        co = self.player
        node = node or co.best_node
        if node not in co.unlocked_nodes:
            raise ActionError(f"尚未掌握 {node} 製程")
        n = self.tech_tree[node]
        cost = self.fab_cost(node)
        if cost > co.cash + 1e-9:
            raise ActionError(f"建廠需 {cost:.0f} 億，現金不足（{co.cash:.1f} 億）")
        co.cash -= cost
        fab = Fab(f"Fab {len(co.fabs) + 1}", node, round(n.fab_capacity * co.capacity_mult),
                  self._base_yield(n), cost, cost, n.build_quarters)
        co.fabs.append(fab)
        self.log(f"{fab.name}（{node}）動工，投資 {cost:.0f} 億，{n.build_quarters} 季後量產")
        return fab

    def fab_cost(self, node: str) -> float:
        return self.tech_tree[node].fab_cost * self.player.fab_cost_mult

    def accept_offer(self, index: int) -> Contract:
        self._require_no_event()
        if not 0 <= index < len(self.offers):
            raise ActionError("無此訂單")
        c = self.offers.pop(index)
        self.player.contracts.append(c)
        self.log(f"簽下 {c.client_name} {c.tech_node} 訂單：每季 {c.wafers_per_quarter:.1f}K 片 × "
                 f"{c.price_per_wafer:.1f} 萬，{c.quarters_left} 季")
        return c

    def offer_risk(self, index: int) -> dict:
        """Expected shortfall/penalty if offer `index` is accepted (see market.offer_risk)."""
        if not 0 <= index < len(self.offers):
            raise ActionError("無此訂單")
        return mkt.offer_risk(self, index)

    def relation(self, client: str) -> float:
        return self.player.relations.get(client, self.market_cfg["relation"]["start"])

    def take_loan(self, amount: float):
        self._require_no_event()
        return finance.take_bank_loan(self, amount)

    def issue_bond(self, amount: float):
        self._require_no_event()
        return finance.issue_bond(self, amount)

    def ipo(self, fraction: float):
        self._require_no_event()
        return finance.ipo(self, fraction)

    def secondary_offering(self, fraction: float):
        self._require_no_event()
        return finance.secondary_offering(self, fraction)

    # ------------------------------------------------------------------ card negotiation (T4)
    def play_card(self, card_id: str) -> dict:
        return nego.play_card(self, card_id)

    def end_round(self) -> Optional[dict]:
        return nego.end_round(self)

    def auto_meeting(self) -> dict:
        return nego.auto_meeting(self)

    def resolve_event(self, choice: int) -> str:
        e = self.pending_event
        if not e:
            raise ActionError("目前沒有待處理事件")
        choices = e.get("choices", [])
        if not choices:
            if choice != -1:
                raise ActionError("此事件沒有選項，請確認後繼續")
            # Effects for no-choice events are applied immediately in _begin_quarter().
            # This path only clears a legacy/stale save that restored such an event as pending.
            self.pending_event = None
            self.log(f"事件「{e['title']}」已確認")
            return e.get("result", "")
        if not 0 <= choice < len(choices):
            raise ActionError("無此選項")
        if not ev.available_choices(self, e)[choice]:
            raise ActionError("條件不足，無法選擇此選項")
        ch = choices[choice]
        ev.apply_effects(self, ch.get("effects", []), e["title"])
        self.pending_event = None
        result = ch.get("result", "")
        self.log(f"事件「{e['title']}」→ {ch['label']}" + (f"：{result}" if result else ""))
        return result

    # ------------------------------------------------------------------ turn
    def step_quarter(self) -> dict:
        self._require_no_event()
        if self.pending_meeting:
            raise ActionError("請先完成年度產能分配會議")
        co, cfg = self.player, self.cfg
        k = cfg["wafers_to_yi"]

        # 1. construction
        for f in co.fabs:
            if not f.operational:
                f.quarters_to_complete -= 1
                if f.operational:
                    self.log(f"{f.name}（{f.node}）完工，開始量產")

        # 2. production -> contracts first, then spot market
        avail = self.capacity_by_node()
        total_cap = sum(avail.values())
        rel = self.market_cfg["relation"]
        revenue = penalty = 0.0
        delivered_by: Dict[str, float] = {}
        for c in co.contracts[:]:
            have = avail.get(c.tech_node, 0.0)
            delivered = min(have, c.wafers_per_quarter)
            avail[c.tech_node] = have - delivered
            delivered_by[c.tech_node] = delivered_by.get(c.tech_node, 0.0) + delivered
            revenue += delivered * c.price_per_wafer * k
            short = c.wafers_per_quarter - delivered
            r = self.relation(c.client_name)
            if short > 1e-6:
                pen = short * c.price_per_wafer * k * cfg["penalty_rate"]
                alloc = nego.allocation(self, c.client_name) if self.allocations else None
                if alloc is not None:
                    pen *= alloc["penalty_mult"]
                penalty += pen
                co.trust -= cfg["trust_loss_shortfall"] * short / c.wafers_per_quarter
                co.relations[c.client_name] = max(0.0, r - rel["loss"] * short / c.wafers_per_quarter)
                c.shortfalls += 1
                self.log(f"⚠ 對 {c.client_name} 短交 {short:.1f}K 片（{c.tech_node}），違約金 "
                         f"{pen:.1f} 億")
            else:
                co.trust += cfg["trust_gain_delivery"] * co.bonus("customer_trust") * tr.mult(self, "trust_gain_mult")
                co.relations[c.client_name] = min(100.0, r + rel["gain"])
            c.quarters_left -= 1
            if c.shortfalls >= rel["cancel_after_shortfalls"] and c.quarters_left > 0:
                co.banned_until[c.client_name] = self.t + rel["ban_quarters"]
                co.contracts.remove(c)
                self.log(f"✖ {c.client_name} 因多次短交取消剩餘 {c.quarters_left} 季合約，"
                         f"{rel['ban_quarters']} 季內不再下單")
            elif c.quarters_left <= 0:
                co.contracts.remove(c)
        # spot market: only what is left of your addressable demand, at oversupply-adjusted prices
        spot = 0.0
        for node, idle in avail.items():
            room = max(0.0, mkt.addressable(self, node) - delivered_by.get(node, 0.0))
            sold = min(idle, room * cfg["spot_fill"])
            price = self.wafer_price(node) * cfg["spot_discount"] * mkt.oversupply_factor(self, node)
            spot += sold * price * k
            avail[node] = idle - sold
        revenue += spot
        co.trust = min(100.0, max(0.0, co.trust))
        utilization = 1 - sum(avail.values()) / total_cap if total_cap else 0.0

        # 3. costs
        opex = sum(self.tech_tree[f.node].fab_cost * cfg["opex_rate"]
                   for f in co.fabs if f.operational) * tr.mult(self, "opex_mult")
        payroll = sum(s.salary for s in co.staff) + cfg["overhead"]
        depreciation = 0.0
        for f in co.fabs:
            if f.operational and f.book_value > 0:
                d = min(f.book_value, f.cost / cfg["depreciation_quarters"])
                f.book_value -= d
                depreciation += d
        interest, principal = finance.service_debt(self)
        rd = self._q_rd
        net_income = revenue - penalty - opex - payroll - interest - rd - depreciation
        co.cash += revenue - penalty - opex - payroll - interest - principal
        dividend = 0.0
        if co.listed and net_income > 0:
            dividend = min(max(0.0, co.cash), net_income * cfg["dividend_payout"])
            co.cash -= dividend

        # 4. yield learning
        learn = cfg["yield_learning"] * co.bonus("yield_boost")
        for f in co.fabs:
            if f.operational:
                f.yield_rate = min(cfg["yield_cap"], f.yield_rate + (cfg["yield_cap"] - f.yield_rate) * learn)

        # 5. liquidity
        if co.cash < 0:
            self._emergency_funding()

        report = dict(
            date=self.date, revenue=revenue, spot=spot, penalty=penalty, opex=opex,
            payroll=payroll, interest=interest, rd=rd, depreciation=depreciation,
            net_income=net_income, principal=principal, dividend=dividend, cash=co.cash, debt=co.debt,
            trust=co.trust, utilization=utilization, node=co.best_node,
            orders_won=self.battle["won"], orders_lost=sum(self.battle["lost"].values()),
        )
        self.history.append(report)
        report["market_cap"] = finance.update_valuation(self)
        report["share_price"] = co.share_price
        report["stake"] = co.stake
        self._evaluate_end_states(report)

        # 6. tick modifiers, advance clock
        for m in self.modifiers[:]:
            m.quarters_left -= 1
            if m.quarters_left <= 0:
                ev.revert(self, m.path, m.op, m.value)
                self.modifiers.remove(m)
        self._q_rd = 0.0
        self.quarter += 1
        if self.quarter > 4:
            self.quarter, self.year = 1, self.year + 1

        if self.game_over is None and self.year > cfg["end_year"]:
            self.game_over = i18n.message(f"任期結束。最終市值 {report['market_cap']:.0f} 億", self.lang)
        if self.game_over is None:
            self._begin_quarter()
        return report

    def _evaluate_end_states(self, report: dict):
        """Update T7 warning streaks and resolve bankruptcy, delisting or acquisition."""
        cfg = self.cfg.get("end_states", {})
        if not cfg.get("enabled", False):
            self.end_state_warning = None
            self.end_state_result = None
            return

        co = self.player
        equity = finance.book_equity(self)
        market_cap = float(report.get("market_cap", 0.0))
        share_price = float(co.share_price)
        stake = float(co.stake)
        rival = finance.strongest_rival_market_value(self)

        # Preserve the original immediate liquidity-bankruptcy rule and attach its figures.
        if self.game_over:
            if self.game_over == "公司破產" and self.end_state_result is None:
                reason = ("Bankruptcy: the company had a funding shortfall and could not obtain emergency financing."
                          if self.lang == "en" else "公司破產：持續資金缺口且銀行拒絕緊急融資。")
                self.end_state_result = {
                    "kind": "bankruptcy", "reason": reason,
                    "book_equity": equity, "market_cap": market_cap, "share_price": share_price,
                    "stake": stake, "rival_name": rival["name"] if rival else None,
                    "rival_market_cap": rival["market_cap"] if rival else None,
                }
            self.end_state_warning = None
            return

        thresholds = {
            "negative_equity": max(1, int(cfg.get("bankruptcy_negative_equity_quarters", 4))),
            "delisting": max(1, int(cfg.get("delisting_quarters", 4))),
            "acquisition": max(1, int(cfg.get("acquisition_quarters", 4))),
        }
        conditions = {
            "negative_equity": equity < 0,
            "delisting": co.listed and (
                share_price < float(cfg.get("delisting_share_price_below", 1.0))
                or market_cap < float(cfg.get("delisting_market_cap_below", 50.0))),
            "acquisition": co.listed and rival is not None
                and stake < float(cfg.get("acquisition_player_stake_below", 0.30))
                and market_cap < rival["market_cap"] * float(cfg.get("acquisition_market_cap_ratio", 0.05)),
        }
        for kind, active in conditions.items():
            self._end_state_streaks[kind] = self._end_state_streaks.get(kind, 0) + 1 if active else 0

        # Bankruptcy takes precedence; otherwise a qualifying acquisition precedes delisting.
        terminal = next((kind for kind in ("negative_equity", "acquisition", "delisting")
                         if self._end_state_streaks[kind] >= thresholds[kind]), None)
        if terminal:
            kind = "bankruptcy" if terminal == "negative_equity" else terminal
            reason = self._end_state_terminal_text(kind, equity, market_cap, share_price, stake, rival)
            self.end_state_result = {
                "kind": kind, "reason": reason, "book_equity": equity, "market_cap": market_cap,
                "share_price": share_price, "stake": stake,
                "rival_name": rival["name"] if rival else None,
                "rival_market_cap": rival["market_cap"] if rival else None,
            }
            self.game_over = reason
            self.end_state_warning = None
            self.log(reason)
            return

        warning_kind = next((kind for kind in ("negative_equity", "acquisition", "delisting")
                             if self._end_state_streaks[kind] > 0), None)
        if warning_kind is None:
            self.end_state_warning = None
            return

        elapsed = self._end_state_streaks[warning_kind]
        remaining = max(0, thresholds[warning_kind] - elapsed)
        message = self._end_state_warning_text(
            warning_kind, elapsed, remaining, equity, market_cap, share_price, stake, rival)
        previous_kind = self.end_state_warning.get("kind") if self.end_state_warning else None
        self.end_state_warning = {
            "kind": warning_kind, "elapsed_quarters": elapsed, "quarters_remaining": remaining,
            "message": message, "book_equity": equity, "market_cap": market_cap,
            "share_price": share_price, "stake": stake,
            "rival_name": rival["name"] if rival else None,
            "rival_market_cap": rival["market_cap"] if rival else None,
        }
        if elapsed == 1 or previous_kind != warning_kind:
            self.log(message)

    def _end_state_warning_text(self, kind, elapsed, remaining, equity, market_cap, share_price, stake, rival):
        if self.lang == "en":
            if kind == "negative_equity":
                return f"WARNING: Book equity is negative ({equity:.1f}) for {elapsed} quarter(s). Raise equity, reduce debt, improve earnings or sell assets; bankruptcy liquidation in {remaining} more quarter(s) unless equity recovers."
            if kind == "acquisition":
                return f"WARNING: Market value ({market_cap:.1f}) is below 5% of {rival['name']} estimated value ({rival['market_cap']:.1f}) and owner stake is {stake:.0%}. Raise equity, improve earnings or restore owner control; acquisition in {remaining} more quarter(s) unless conditions recover."
            return f"WARNING: Listed-company price ({share_price:.2f}) or market value ({market_cap:.1f}) is below the delisting threshold. Consider an equity offering, earnings recovery or asset sales; delisting in {remaining} more quarter(s) unless conditions recover."
        if kind == "negative_equity":
            return f"警告：帳面淨值已連續 {elapsed} 季為負（{equity:.1f} 億）；可考慮增資、減債、改善獲利或出售資產，若未改善，{remaining} 季後將破產清算。"
        if kind == "acquisition":
            return f"警告：市值 {market_cap:.1f} 億低於 {rival['name']} 估計市值的 5%，且經營團隊持股僅 {stake:.0%}；可考慮增資、改善獲利或提高控制權，若未改善，{remaining} 季後可能遭併購。"
        return f"警告：上市公司股價 {share_price:.2f} 元或市值 {market_cap:.1f} 億低於下市門檻；可考慮增資、改善獲利或處分資產，若未改善，{remaining} 季後將下市。"

    def _end_state_terminal_text(self, kind, equity, market_cap, share_price, stake, rival):
        if self.lang == "en":
            if kind == "bankruptcy":
                return f"Bankruptcy liquidation: book equity remained negative for 4 consecutive quarters (final equity {equity:.1f})."
            if kind == "acquisition":
                return f"Acquired by {rival['name']}: market value {market_cap:.1f} is below 5% of the rival's estimated value {rival['market_cap']:.1f}, with owner stake at {stake:.0%}."
            if kind == "delisting":
                return f"Delisted: share price {share_price:.2f} or market value {market_cap:.1f} remained below the threshold for 4 consecutive quarters."
        if kind == "bankruptcy":
            return f"破產清算：帳面淨值連續 4 季為負（最終淨值 {equity:.1f} 億）。"
        if kind == "acquisition":
            return f"遭{rival['name']}併購：本公司市值 {market_cap:.1f} 億低於對手估計市值 {rival['market_cap']:.1f} 億的 5%，經營團隊持股 {stake:.0%}。"
        return f"股票下市：股價 {share_price:.2f} 元或市值 {market_cap:.1f} 億連續 4 季低於門檻。"

    def _emergency_funding(self):
        co = self.player
        need = -co.cash
        avail = finance.bank_credit_available(self)
        if avail >= need:
            from .models import Loan
            co.loans.append(Loan("emergency", need, finance.loan_rate(self, "emergency"),
                                 self.cfg["finance"]["bank_term"]))
            co.cash = 0.0
            co.trust = max(0.0, co.trust - 3)
            self.log(f"現金不足，緊急融資 {need:.1f} 億（高利率）")
            self._distress = 0
        else:
            self._distress += 1
            self.log(f"⚠ 資金缺口 {need:.1f} 億且銀行拒絕融資（{self._distress}/{self.cfg['distress_quarters']}）")
            if self._distress >= self.cfg["distress_quarters"]:
                self.game_over = "公司破產"
        if co.cash >= 0:
            self._distress = 0

    def _begin_quarter(self):
        self._q_rd_by_tech = {}
        self._check_unlock()
        comp.update(self)
        tr.quarter_start(self)
        self._generate_offers()
        e = ev.roll_event(self)
        if e:
            self.fired_events.add(e["id"])
            if e.get("effects"):
                ev.apply_effects(self, e["effects"], e["title"])
            if e.get("choices"):
                self.pending_event = e
            else:
                self.log(f"事件「{e['title']}」：{e.get('text', '')}")
        # card negotiation: annual meeting after the event roll (the event is handled first)
        if self.quarter == self.cfg.get("card_battle", {}).get("meeting_quarter") and nego.enabled(self):
            nego.start_meeting(self)

    def _client_pool(self, node: str) -> List[dict]:
        co = self.player
        active = [c for c in self.clients if c["from"] <= self.year <= c.get("to", 9999)
                  and co.banned_until.get(c["name"], -1) <= self.t and not tr.client_banned(self, c["name"])]
        tier = "leading" if node == co.best_node else "mature"
        pool = [c for c in active if c["tier"] == tier]
        return pool or active

    def _reserve_offers(self, committed: Dict[str, float]) -> int:
        """Meeting reserve guarantee: a client with reserve > 0 gets at least one offer of
        reserve × its reference volume per quarter while the market on that node has room."""
        m, co, n_added = self.market_cfg, self.player, 0
        offered = {o.client_name for o in self.offers}
        for name in sorted(self.allocations):
            a = nego.allocation(self, name)
            if a is None or a["reserve"] <= 0 or name in offered:
                continue
            cl = next((c for c in self.clients if c["name"] == name), None)
            if (cl is None or not cl["from"] <= self.year <= cl.get("to", 9999)
                    or co.banned_until.get(name, -1) > self.t or tr.client_banned(self, name)):
                continue
            node = a["node"] if a["node"] in co.unlocked_nodes else co.best_node
            tn = self.tech_tree[node]
            vol = round(a["reserve"] * tn.fab_capacity * 3 * tn.base_yield * cl["vol_max"], 1)
            open_ = (mkt.node_demand(self, node) * m["contract_fraction"] * comp.share(self, node)
                     - committed.get(node, 0.0) - sum(o.wafers_per_quarter for o in self.offers if o.tech_node == node))
            if vol <= 0 or open_ < vol:
                continue
            price = (self.wafer_price(node) * cl.get("price_mult", 1.0) * mkt.oversupply_factor(self, node)
                     * a["price_mult"])
            self.offers.append(Contract(name, node, vol, round(price, 2), 4))
            n_added += 1
        return n_added

    def _generate_offers(self):
        """Offers come out of the bounded market: on each node, the contract part of your addressable
        demand that is not yet under contract. Rivals win some of the offers (shown in the log)."""
        m = self.market_cfg
        co = self.player
        self.offers = []
        committed = self.committed_by_node()
        lost: Dict[str, int] = {}
        won = 0
        for node in co.unlocked_nodes:
            s = comp.share(self, node)
            open_ = mkt.node_demand(self, node) * m["contract_fraction"] * s - committed.get(node, 0.0)
            tn = self.tech_tree[node]
            ref = tn.fab_capacity * 3 * tn.base_yield
            if open_ <= ref * m["min_offer_fraction"]:
                continue
            pool = self._client_pool(node)
            if not pool:
                continue
            budget = open_ * m["offer_rate"] / max(s, 0.05)      # incl. offers rivals will win
            for _ in range(m["max_offers_per_node"]):
                if budget <= ref * m["min_offer_fraction"]:
                    break
                weights = [0.5 + self.relation(c["name"]) / 100 for c in pool]
                cl = self.rng.choices(pool, weights)[0]
                vol = min(budget, ref * self.rng.uniform(cl["vol_min"], cl["vol_max"]))
                budget -= vol
                price = (self.wafer_price(node) * self.rng.uniform(0.9, 1.1) * cl.get("price_mult", 1.0)
                         * mkt.oversupply_factor(self, node))
                leading = cl["tier"] == "leading" and node == co.best_node
                alloc = nego.allocation(self, cl["name"]) if self.allocations else None
                if alloc is not None:                   # meeting allocation replaces the hidden roll
                    price *= alloc["price_mult"]
                    win = alloc["share"]
                else:
                    win = comp.share(self, node, leading=leading)
                if self.rng.random() > win:
                    winner = comp.pick_winner(self, node)
                    key = winner.name if winner else "其他業者"
                    lost[key] = lost.get(key, 0) + 1
                    continue
                keep = tr.client_keep_prob(self, cl["name"])
                if keep < 1.0 and self.rng.random() > keep:      # no RNG draw unless a trait applies
                    lost["客戶疑慮"] = lost.get("客戶疑慮", 0) + 1
                    continue
                won += 1
                self.offers.append(Contract(cl["name"], node, round(vol, 1), round(price, 2),
                                            self.rng.randint(4, 8)))
        if self.allocations:
            won += self._reserve_offers(committed)
        self.battle = {"won": won, "lost": lost}
        if lost:
            self.log(f"訂單爭奪：拿下 {won} 張，被搶 {sum(lost.values())} 張（"
                     + "、".join(f"{k} {v}" for k, v in lost.items()) + "）")
