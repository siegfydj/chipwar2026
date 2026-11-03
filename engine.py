from dataclasses import dataclass, field
from typing import Dict, List, Optional

@dataclass
class TechNode:
    name: str              # e.g., "0.35um", "0.18um", "7nm", "3nm"
    year: int              # 歷史對應年份
    rd_cost: float         # 研發成本 (億)
    fab_cost: float        # 建廠成本 (億)
    base_yield: float      # 量產起始良率 (0.0 ~ 1.0)

@dataclass
class KeyFigure:
    name: str              # e.g., "張忠謀", "Morris Chang"
    role: str              # "Founder", "COO", "R&D Head"
    bonus_type: str        # "yield_boost", "cost_reduction", "customer_trust"
    value: float           # 加成數值

@dataclass
class SemiconductorCompany:
    name: str
    cash: float
    debt: float
    tech_node: str
    fab_capacity: int      # 晶圓產能 (K wpm)
    yield_rate: float
    staff: List[KeyFigure] = field(default_factory=list)

class SemiconductorHistoryEngine:
    def __init__(self):
        self.year = 1987   # 以台積電創立年為起點
        self.quarter = 1
        
        # 科技樹歷史對應表 (半導體微縮史)
        self.tech_tree: Dict[str, TechNode] = {
            "0.35um": TechNode("0.35um", 1995, 50, 200, 0.6),
            "0.18um": TechNode("0.18um", 2000, 120, 500, 0.5),
            "7nm": TechNode("7nm", 2018, 800, 3000, 0.4),
            "3nm": TechNode("3nm", 2023, 2000, 8000, 0.3)
        }

    def advance_time(self):
        self.quarter += 1
        if self.quarter > 4:
            self.quarter = 1
            self.year += 1
if __name__ == "__main__":
    # 初始化引擎
    engine = SemiconductorHistoryEngine()
    print(f"遊戲起始年份：{engine.year} Q{engine.quarter}")
    
    # 測試科技樹讀取
    node_7nm = engine.tech_tree["7nm"]
    print(f"7nm 節點：對應年份 {node_7nm.year} 年，建廠成本 {node_7nm.fab_cost} 億")
    
    # 測試推進時間
    engine.advance_time()
    print(f"推進後：{engine.year} Q{engine.quarter}")