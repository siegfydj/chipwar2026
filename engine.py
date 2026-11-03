from dataclasses import dataclass, field
from typing import Dict, List, Optional

@dataclass
class TechNode:
    name: str              # e.g., "2um", "0.35um", "7nm"
    year: int              # 歷史對應年份
    rd_cost: float         # 研發成本 (億)
    fab_cost: float        # 建廠成本 (億)
    base_yield: float      # 量產起始良率 (0.0 ~ 1.0)

@dataclass
class KeyFigure:
    name: str              # e.g., "張忠謀"
    role: str              # "Founder", "COO"
    bonus_type: str        # "yield_boost", "customer_trust"
    value: float

@dataclass
class Contract:
    client_name: str       # e.g., "Qualcomm", "NVIDIA"
    tech_node: str
    wafers_ordered: int    # 訂單晶圓數
    price_per_wafer: float # 單價 (萬/片)
    quarters_left: int     # 合約剩餘季度

@dataclass
class Company:
    name: str
    cash: float            # 現金 (億)
    debt: float            # 負債 (億)
    tech_node: str         # 當前製程
    fab_capacity: int      # 產能 (K wpm / 千片每月)
    yield_rate: float      # 良率
    staff: List[KeyFigure] = field(default_factory=list)
    active_contracts: List[Contract] = field(default_factory=list)

class SemiconductorEngine:
    def __init__(self, player_name: str = "台積電"):
        self.year = 1987
        self.quarter = 1
        
        # 1. 半導體科技樹
        self.tech_tree: Dict[str, TechNode] = {
            "2um": TechNode("2um", 1987, 20, 100, 0.7),
            "0.35um": TechNode("0.35um", 1995, 50, 200, 0.6),
            "0.18um": TechNode("0.18um", 2000, 120, 500, 0.5),
            "7nm": TechNode("7nm", 2018, 800, 3000, 0.4),
            "3nm": TechNode("3nm", 2023, 2000, 8000, 0.3)
        }
        
        # 2. 公司初始化
        self.companies: Dict[str, Company] = {
            player_name: Company(
                name=player_name, cash=150.0, debt=0.0,
                tech_node="2um", fab_capacity=10, yield_rate=0.7,
                staff=[KeyFigure("張忠謀", "Founder", "customer_trust", 1.2)]
            )
        }
        
        # 初始派一張示範合約給玩家
        self.companies[player_name].active_contracts.append(
            Contract("Texas Instruments", "2um", 5, 5.0, 4)
        )

    def step_quarter(self):
        """核心回合結算：合約營收、營運成本、良率演進"""
        print(f"\n=== 遊戲年份: {self.year} Q{self.quarter} ===")
        
        for name, comp in self.companies.items():
            revenue = 0.0
            # 計算合約營收 (產能 * 3個月 * 良率 * 合約單價)
            for contract in comp.active_contracts[:]:
                effective_wafers = int(comp.fab_capacity * 3 * comp.yield_rate)
                revenue += effective_wafers * contract.price_per_wafer
                contract.quarters_left -= 1
                if contract.quarters_left <= 0:
                    comp.active_contracts.remove(contract)
            
            # 財務支出 (廠房維護、人事、利息)
            cost = (comp.fab_capacity * 1.2) + (len(comp.staff) * 2.5) + (comp.debt * 0.02)
            net_income = revenue - cost
            comp.cash += net_income
            
            # 良率隨時間自然微幅爬坡
            if comp.yield_rate < 0.95:
                comp.yield_rate = min(0.95, comp.yield_rate + 0.015)
                
            print(f"[{name}] 現金: {comp.cash:.1f}億 | 營收: {revenue:.1f}億 | 成本: {cost:.1f}億 | 淨利: {net_income:.1f}億 | 良率: {comp.yield_rate:.2f}")

        # 時間推進
        self.quarter += 1
        if self.quarter > 4:
            self.quarter = 1
            self.year += 1

if __name__ == "__main__":
    game = SemiconductorEngine("台積電")
    # 模擬跑 4 個季度
    for _ in range(4):
        game.step_quarter()