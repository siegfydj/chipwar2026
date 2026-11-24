"""Minimal text UI for playtesting. Run: python -m chipwar"""
from __future__ import annotations

import sys

from . import events as ev
from . import finance
from .engine import SemiconductorEngine
from .finance import ActionError


def status(g: SemiconductorEngine):
    co = g.player
    print(f"\n══════ {g.date} ── {co.name} ══════")
    print(f"現金 {co.cash:8.1f} 億 | 負債 {co.debt:7.1f} 億 | 信任 {co.trust:5.1f} | "
          f"股價 {co.share_price:6.1f} 元 | 持股 {co.stake:.1%} | {'上市' if co.listed else '未上市'}")
    cap, com = g.capacity_by_node(), g.committed_by_node()
    for f in co.fabs:
        st = "量產中" if f.operational else f"建廠中（剩 {f.quarters_to_complete} 季）"
        print(f"  {f.name:7} {f.node:7} {f.capacity:4d}K/月  良率 {f.yield_rate:.0%}  {st}")
    for node in sorted(set(cap) | set(com), key=g.node_order.index):
        print(f"  [{node}] 季產能 {cap.get(node, 0):6.1f}K 片 / 已承諾 {com.get(node, 0):6.1f}K 片 "
              f"/ 市價 {g.wafer_price(node):.1f} 萬")
    for tid in g.research_targets():
        if co.rd_progress.get(tid):
            print(f"  研發中：{g.techs.techs[tid]['name_zh']}  {co.rd_progress[tid]:.0f} / {g.tech_cost(tid):.0f} 億")
    rivals = [f"{r.name} {r.node}" for r in g.rivals if r.node]
    if rivals:
        print("  對手：" + " | ".join(rivals))
    for m in g.messages[-6:]:
        print("  •", m)
    g.messages.clear()


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        sys.exit(0)


def num(prompt: str) -> float:
    try:
        return float(ask(prompt))
    except ValueError:
        raise ActionError("cli_number")


def handle_event(g: SemiconductorEngine):
    e = g.pending_event
    print(f"\n★ 事件：{e['title']}\n  {e.get('text', '')}")
    ok = ev.available_choices(g, e)
    for i, ch in enumerate(e["choices"]):
        print(f"  {i + 1}. {ch['label']}" + ("" if ok[i] else "（條件不足）"))
    while g.pending_event:
        try:
            print("  →", g.resolve_event(int(ask("選擇：")) - 1))
        except (ValueError, ActionError) as err:
            print("  ✗", err)


def finance_menu(g: SemiconductorEngine):
    co = g.player
    print(f"  銀行額度 {finance.bank_credit_available(g):.1f} 億 @ {finance.loan_rate(g, 'bank'):.2%} | "
          f"發債額度 {finance.bond_capacity(g):.1f} 億 @ {finance.loan_rate(g, 'bond'):.2%}")
    print("  1.銀行借款  2.發行公司債  3." + ("現金增資" if co.listed else "IPO 上市") + "  0.返回")
    c = ask("> ")
    if c == "1":
        g.take_loan(num("金額（億）："))
    elif c == "2":
        g.issue_bond(num("金額（億）："))
    elif c == "3":
        pct = num("釋股比例 %：") / 100
        (g.secondary_offering if co.listed else g.ipo)(pct)


SAVE_PATH = "chipwar_save.json"


def main():
    import argparse
    ap = argparse.ArgumentParser(prog="python -m chipwar")
    ap.add_argument("seed", nargs="?", type=int)
    ap.add_argument("--lang", default="zh", help="event text language: zh (default) or en")
    ap.add_argument("--load", metavar="FILE", help="continue a saved game")
    ap.add_argument("--difficulty", default="normal", choices=["easy", "normal", "hard"])
    ap.add_argument("--offset", default="none", choices=["none", "small", "mid", "big"],
                    help="history offset level (R-030; step 1 only records it)")
    ap.add_argument("--company", default=None,
                    help="tsmc, umc, chartered, samsung, globalfoundries, smic, intel_foundry, startup")
    a = ap.parse_args()
    from . import save
    company = a.company
    if not a.load and company is None:
        from .engine import load_json
        cs = load_json("companies.json")
        print("選擇公司：")
        for i, c in enumerate(cs):
            print(f"  {i + 1}. {c['name_zh']}（{c['start_year']} 年起，難度 {c['difficulty']}）{c['desc_zh']}")
        pick = ask("編號（Enter = 台積電）：")
        company = cs[int(pick) - 1]["id"] if pick.isdigit() and 0 < int(pick) <= len(cs) else "tsmc"
    g = save.load_game(a.load) if a.load else SemiconductorEngine(seed=a.seed, lang=a.lang, difficulty=a.difficulty,
                                                                  company=company, offset=a.offset)
    while not g.game_over:
        if g.pending_event:
            handle_event(g)
        if g.pending_meeting and not g.pending_event:
            g.auto_meeting()    # T4 P1: no meeting UI yet; staff negotiates (result is in the log)
        status(g)
        print("1.下一季  2.訂單  3.研發  4.建廠  5.財務  6.存檔  7.讀檔  0.離開")
        c = ask("> ")
        try:
            if c == "1":
                r = g.step_quarter()
                print(f"  營收 {r['revenue']:.1f}（現貨 {r['spot']:.1f}）  淨利 {r['net_income']:.1f}  "
                      f"稼動率 {r['utilization']:.0%}")
            elif c == "2":
                for i, o in enumerate(g.offers):
                    risk = g.offer_risk(i)
                    warn = (f"  ⚠ 產能不足：{risk['quarters_short']} 季短交，預估違約金 {risk['expected_penalty']:.1f} 億"
                            + ("，客戶可能取消合約" if risk["cancel_risk"] else "")) if risk["risky"] else ""
                    print(f"  {i + 1}. {o.client_name:18} {o.tech_node:7} 每季 {o.wafers_per_quarter:5.1f}K 片 × "
                          f"{o.price_per_wafer:5.1f} 萬 × {o.quarters_left} 季{warn}")
                if g.offers:
                    pick = ask("接受哪一張（Enter 跳過）：")
                    if pick:
                        idx = int(pick) - 1
                        if (0 <= idx < len(g.offers) and g.offer_risk(idx)["risky"]
                                and ask("此單會短交，確定接受？(y/n) ").lower() != "y"):
                            continue
                        g.accept_offer(idx)
            elif c == "3":
                targets = g.research_targets()
                sug = g.suggested_target()
                for i, tid in enumerate(targets):
                    t = g.techs.techs[tid]
                    print(f"  {i + 1}. {t['name_zh']:12} "
                          f"{g.player.rd_progress.get(tid, 0):.0f}/{g.tech_cost(tid):.0f} 億"
                          + ("  ← 建議" if tid == sug else ""))
                pick = ask("研發哪一項（Enter = 建議）：")
                target = targets[int(pick) - 1] if pick.isdigit() and 0 < int(pick) <= len(targets) else sug
                g.research(num("投入研發金額（億）："), target)
            elif c == "4":
                node = g.player.best_node
                print(f"  {node} 新廠造價 {g.fab_cost(node):.0f} 億")
                if ask("確認建廠？(y/n) ").lower() == "y":
                    g.build_fab(node)
            elif c == "5":
                finance_menu(g)
            elif c == "6":
                path = ask(f"存檔路徑（Enter = {SAVE_PATH}）：") or SAVE_PATH
                save.save_game(g, path)
                print(f"  已存檔：{path}")
            elif c == "7":
                path = ask(f"讀檔路徑（Enter = {SAVE_PATH}）：") or SAVE_PATH
                try:
                    g = save.load_game(path)
                    print(f"  已讀取：{path}（{g.date}）")
                except (OSError, ValueError, KeyError) as err:
                    print("  ✗ 讀檔失敗：", err)
            elif c == "0":
                return
        except (ActionError, ValueError) as err:
            print("  ✗", err)
    print(f"\n=== GAME OVER：{g.game_over} ===")


if __name__ == "__main__":
    main()
