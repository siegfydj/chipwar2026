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
from . import i18n
from . import market as mkt
from . import finance
from .finance import ActionError
from .models import Company, Contract, Fab, KeyFigure, Market, Modifier, TechNode

DATA_DIR = Path(__file__).parent / "data"


def load_json(name: str):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


class SemiconductorEngine:
    def __init__(self, player_name: str = "台積電", seed: Optional[int] = None, lang: str = "zh",
                 difficulty: str = "normal"):
        self.rng = random.Random(seed)
        self.cfg: dict = load_json("config.json")
        self.market_cfg: dict = load_json("market.json")
        presets = load_json("difficulty.json")
        if difficulty not in presets or difficulty.startswith("_"):
            raise ValueError(f"unknown difficulty '{difficulty}'")
        self.difficulty = difficulty
        self.diff: dict = presets[difficulty]
        nodes = sorted(load_json("tech_nodes.json"), key=lambda d: d["year"])
        self.tech_tree: Dict[str, TechNode] = {d["name"]: TechNode(**d) for d in nodes}
        self.node_order: List[str] = list(self.tech_tree)
        self.clients: List[dict] = load_json("clients.json")
        self.lang = lang
        self.event_defs: List[dict] = i18n.localize(load_json("events.json"), i18n.load(lang))
        comp_data = load_json("competitors.json")
        self.comp_cfg: dict = comp_data["settings"]
        self.rivals: List[comp.Rival] = comp.load_rivals(comp_data)

        self.year, self.quarter = self.cfg["start_year"], 1
        self.market = Market(base_rate=self.cfg["base_rate"])
        self.modifiers: List[Modifier] = []
        self.fired_events: set = set()
        self.pending_event: Optional[dict] = None
        self.offers: List[Contract] = []
        self.history: List[dict] = []
        self.messages: List[str] = []
        self.game_over: Optional[str] = None
        self._q_rd = 0.0
        self._distress = 0
        self.battle: dict = {"won": 0, "lost": {}}     # this quarter's offer contest

        s = self.cfg["start"]
        first = self.tech_tree[self.node_order[0]]
        self.player = Company(
            name=player_name, cash=s["cash"] * self.diff["start_cash_mult"], trust=s["trust"],
            shares_total=s["shares"], player_shares=s["shares"] * s["player_stake"],
            unlocked_nodes=[first.name],
            staff=[KeyFigure(**k) for k in s["staff"]],
        )
        self.player.fabs.append(Fab("Fab 1", first.name, first.fab_capacity,
                                    first.base_yield, first.fab_cost, first.fab_cost))
        for c in s["contracts"]:
            self.player.contracts.append(Contract(**c))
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
        self.messages.append(f"[{self.date}] {msg}")

    def add_modifier(self, path: str, op: str, value: float, quarters: int, source: str = ""):
        ev._apply(self, path, op, value)
        self.modifiers.append(Modifier(path, op, value, quarters, source))

    def wafer_price(self, node: str) -> float:
        """Current market price (萬/wafer): launch price eroding with node age."""
        n = self.tech_tree[node]
        age_q = max(0, (self.year - n.year) * 4 + self.quarter - 1)
        erosion = max(self.cfg["price_floor"], (1 - self.cfg["price_erosion_per_quarter"]) ** age_q)
        return n.wafer_price * erosion * self.market.price_mult * comp.price_factor(self, node)

    def next_research_node(self) -> Optional[str]:
        i = self.node_order.index(self.player.best_node) + 1
        return self.node_order[i] if i < len(self.node_order) else None

    def effective_rd_cost(self, node: str) -> float:
        """Researching ahead of history costs more; following later is cheaper."""
        n, c = self.tech_tree[node], self.cfg
        years = n.year - self.year
        if years > 0:
            return n.rd_cost * (1 + c["rd_early_penalty_per_year"] * years)
        return n.rd_cost * max(c["rd_late_floor"], 1 - c["rd_late_discount_per_year"] * -years)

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

    def research(self, amount: float) -> bool:
        """Invest in the next node. Returns True if it got unlocked."""
        self._require_no_event()
        node = self.next_research_node()
        if node is None:
            raise ActionError("已達最先進製程")
        if amount <= 0 or amount > self.player.cash + 1e-9:
            raise ActionError("研發金額無效或現金不足")
        self.player.cash -= amount
        self._q_rd += amount
        prog = self.player.rd_progress
        prog[node] = prog.get(node, 0.0) + amount * self.player.bonus("rd_speed")
        return self._check_unlock()

    def _check_unlock(self) -> bool:
        node = self.next_research_node()
        if node and self.player.rd_progress.get(node, 0.0) >= self.effective_rd_cost(node):
            self.player.unlocked_nodes.append(node)
            self.player.rd_progress.pop(node)
            self.log(f"研發突破！{node} 製程開發完成，可以建廠量產")
            return True
        return False

    def build_fab(self, node: Optional[str] = None) -> Fab:
        self._require_no_event()
        co = self.player
        node = node or co.best_node
        if node not in co.unlocked_nodes:
            raise ActionError(f"尚未掌握 {node} 製程")
        n = self.tech_tree[node]
        cost = n.fab_cost
        if cost > co.cash + 1e-9:
            raise ActionError(f"建廠需 {cost:.0f} 億，現金不足（{co.cash:.1f} 億）")
        co.cash -= cost
        fab = Fab(f"Fab {len(co.fabs) + 1}", node, n.fab_capacity, n.base_yield,
                  cost, cost, n.build_quarters)
        co.fabs.append(fab)
        self.log(f"{fab.name}（{node}）動工，投資 {cost:.0f} 億，{n.build_quarters} 季後量產")
        return fab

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

    def resolve_event(self, choice: int) -> str:
        e = self.pending_event
        if not e:
            raise ActionError("目前沒有待處理事件")
        choices = e.get("choices", [])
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
                penalty += short * c.price_per_wafer * k * cfg["penalty_rate"]
                co.trust -= cfg["trust_loss_shortfall"] * short / c.wafers_per_quarter
                co.relations[c.client_name] = max(0.0, r - rel["loss"] * short / c.wafers_per_quarter)
                c.shortfalls += 1
                self.log(f"⚠ 對 {c.client_name} 短交 {short:.1f}K 片（{c.tech_node}），違約金 "
                         f"{short * c.price_per_wafer * k * cfg['penalty_rate']:.1f} 億")
            else:
                co.trust += cfg["trust_gain_delivery"] * co.bonus("customer_trust")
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
                   for f in co.fabs if f.operational)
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
            self.game_over = f"任期結束。最終市值 {report['market_cap']:.0f} 億"
        if self.game_over is None:
            self._begin_quarter()
        return report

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
        self._check_unlock()
        comp.update(self)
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

    def _client_pool(self, node: str) -> List[dict]:
        co = self.player
        active = [c for c in self.clients if c["from"] <= self.year <= c.get("to", 9999)
                  and co.banned_until.get(c["name"], -1) <= self.t]
        tier = "leading" if node == co.best_node else "mature"
        pool = [c for c in active if c["tier"] == tier]
        return pool or active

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
                if self.rng.random() > comp.share(self, node, leading=leading):
                    winner = comp.pick_winner(self, node)
                    key = winner.name if winner else "其他業者"
                    lost[key] = lost.get(key, 0) + 1
                    continue
                won += 1
                self.offers.append(Contract(cl["name"], node, round(vol, 1), round(price, 2),
                                            self.rng.randint(4, 8)))
        self.battle = {"won": won, "lost": lost}
        if lost:
            self.log(f"訂單爭奪：拿下 {won} 張，被搶 {sum(lost.values())} 張（"
                     + "、".join(f"{k} {v}" for k, v in lost.items()) + "）")
