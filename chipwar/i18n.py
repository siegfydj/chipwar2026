"""Event text localisation. Translations live in data/events_<lang>.json:

    {"<event id>": {"title": "...", "text": "...", "choices": [{"label": "...", "result": "..."}]}}

Chinese (zh) is the source language inside events.json. Missing ids fall back to Chinese.

A title or text may contain the token ``{date}`` where the event names its own date; the original wording
of that phrase lives in the event's ``date_text`` ({"title": ..., "text": ...}) and a translation brings its
own ``date_text``. chipwar/scenario.py ``apply_events`` fills the token (R-030).
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Dict, List

DATA_DIR = Path(__file__).parent / "data"
SOURCE_LANG = "zh"


def load(lang: str) -> Dict[str, dict]:
    if lang == SOURCE_LANG:
        return {}
    path = DATA_DIR / f"events_{lang}.json"
    if not path.exists():
        raise ValueError(f"no translation file for language '{lang}'")
    return json.loads(path.read_text(encoding="utf-8"))


def localize(events: List[dict], tr: Dict[str, dict]) -> List[dict]:
    out = []
    for e in events:
        t = tr.get(e["id"])
        if t:
            e = copy.deepcopy(e)
            for k in ("title", "text"):
                if t.get(k):
                    e[k] = t[k]
            e["date_text"] = copy.deepcopy(t.get("date_text", {}))      # the Chinese phrases do not fit a translation
            tch = t.get("choices", [])
            if tch and len(tch) == len(e.get("choices", [])):
                for ch, c in zip(e.get("choices", []), tch):
                    ch.update({k: v for k, v in c.items() if k in ("label", "result") and v})
        out.append(e)
    return out


def message(text: str, lang: str = "zh") -> str:
    """Translate engine-generated status messages for the browser/CLI English locale."""
    if lang != "en":
        return text
    import re

    exact = {
        "請先處理當前事件": "Resolve the current event first.",
        "沒有可研發的技術": "There are no technologies available for research.",
        "無法研發此技術": "This technology cannot be researched.",
        "研發金額無效或現金不足": "Invalid R&D investment or insufficient cash.",
        "無此訂單": "Contract offer not found.",
        "目前沒有待處理事件": "There is no pending event.",
        "無此選項": "Choice not found.",
        "條件不足，無法選擇此選項": "Requirements not met; this choice is unavailable.",
        "公司破產": "The company has gone bankrupt.",
        "請先完成年度產能分配會議": "Finish the annual capacity-allocation meeting first.",
        "目前沒有進行中的會議": "There is no meeting in progress.",
        "無此卡片": "Card not found.",
        "此卡不在手牌中": "This card is not in your hand.",
        "此卡不是玩家卡": "This is not a player card.",
        "本場會議已使用過此卡": "This card has already been played in this meeting.",
    }
    if text in exact:
        return exact[text]
    if text.startswith("年度產能分配會議："):
        parts = re.findall(r"拿下 (\d+)%（(.+?)）", text)
        return "Annual capacity-allocation meeting: " + ", ".join(f"won {p}% ({c})" for p, c in parts)

    patterns = [
        (r"^匯率 ([A-Z]{3}) ([\d.]+)→([\d.]+)：已實現匯兌損益 ([+-][\d.]+) 億，未實現 ([+-][\d.]+) 億$",
         r"FX \1 \2→\3: realized FX gain/loss \4 hundred million, unrealized \5 hundred million."),
        (r"^借款金額必須大於 0$", r"Loan amount must be greater than zero."),
        (r"^銀行授信額度不足（剩餘 ([\d.]+) 億）$", r"Insufficient bank credit (\1 hundred million remaining)."),
        (r"^公司需先上市（IPO）才能發行公司債$", r"The company must complete an IPO before issuing bonds."),
        (r"^公司債最低發行額 ([\d.]+) 億$", r"Minimum bond issuance is NT$\1 hundred million."),
        (r"^發債額度不足（剩餘 ([\d.]+) 億）$", r"Insufficient bond capacity (NT$\1 hundred million remaining)."),
        (r"^公司已上市$", r"The company is already publicly listed."),
        (r"^IPO 釋股比例需介於 0 ~ ([\d.]+%)$", r"IPO equity offering must be between 0 and \1."),
        (r"^上市條件：近 4 季中至少 (\d+) 季獲利$", r"IPO requirement: profitable in at least \1 of the last 4 quarters."),
        (r"^公司需先上市$", r"The company must be listed first."),
        (r"^現金增資比例需介於 0 ~ ([\d.]+%)$", r"Secondary offering must be between 0 and \1."),
        (r"^距上次募資未滿 (\d+) 季$", r"The required \1-quarter fundraising cooldown has not elapsed."),
        (r"^讀檔失敗：(.+)$", r"Failed to load save: \1"),
        (r"^遊戲已結束：(.+)$", r"Game over: \1"),
        (r"^尚未滿足前置技術：(.+)$", r"Prerequisite technologies not completed: \1"),
        (r"^尚未掌握 (.+) 製程$", r"The \1 process node has not been unlocked."),
        (r"^建廠需 ([\d.]+) 億，現金不足（([\d.]+) 億）$", r"Fab construction costs NT$\1 hundred million; insufficient cash (NT$\2 hundred million available)."),
        (r"^研發突破！(.+) 製程開發完成，可以建廠量產$", r"R&D breakthrough! The \1 process node is ready for fab construction and mass production."),
        (r"^研發完成：(.+)$", r"Research completed: \1"),
        (r"^(.+)（(.+)）動工，投資 ([\d.]+) 億，(\d+) 季後量產$", r"\1 (\2) construction started; investment NT$\3 hundred million; production in \4 quarters."),
        (r"^簽下 (.+) (.+) 訂單：每季 ([\d.]+)K 片 × ([\d.]+) 萬，(\d+) 季$", r"Contract signed with \1 for \2: \3K wafers/quarter at NT$\4 ten-thousand per wafer for \5 quarters."),
        (r"^⚠ 對 (.+) 短交 ([\d.]+)K 片（(.+)），違約金 ([\d.]+) 億$", r"⚠ Short delivery to \1: \2K wafers (\3); penalty NT$\4 hundred million."),
        (r"^✖ (.+) 因多次短交取消剩餘 (\d+) 季合約，(\d+) 季內不再下單$", r"✖ \1 contract cancelled after repeated short deliveries; \2 quarters remaining. No new orders for \3 quarters."),
        (r"^現金不足，緊急融資 ([\d.]+) 億（高利率）$", r"Cash shortfall: emergency financing of NT$\1 hundred million at a high interest rate."),
        (r"^⚠ 資金缺口 ([\d.]+) 億且銀行拒絕融資（(\d+)/(\d+)）$", r"⚠ Funding gap of NT$\1 hundred million; bank financing denied (distress quarter \2 of \3)."),
        (r"^談判點數不足（需要 (\d+)，剩餘 (\d+)）$", r"Not enough negotiation points (need \1, \2 left)."),
        (r"^尚未研發所需技術：(.+)$", r"Required technology not researched: \1"),
        (r"^公司類型不符（限 (.+)）$", r"Company type not allowed (\1 only)."),
        (r"^與 (.+) 的關係不足（需要 ([\d.]+)，目前 ([\d.]+)）$", r"Relationship with \1 too low (need \2, now \3)."),
        (r"^現金不足（需要 ([\d.]+) 億，現有 ([-\d.]+) 億）$", r"Insufficient cash (need NT$\1 hundred million, have NT$\2 hundred million)."),
        (r"^任期結束。最終市值 ([\d.]+) 億$", r"Term ended. Final market capitalization: NT$\1 hundred million."),
        # T10 executives
        (r"^高管加入：(.+)$", r"Executive joined: \1"),
        (r"^高管退休：(.+)$", r"Executive retired: \1"),
        (r"^高管離職：(.+)$", r"Executive left: \1"),
        (r"^人才市場開放：(\d+) 位候選高管$", r"Talent market open: \1 executive candidates."),
        (r"^(.+) 休假結束，回到工作崗位$", r"\1 is back from leave."),
        (r"^⚠ (.+) 精力耗盡，請假 (\d+) 季$", r"⚠ \1 is exhausted and takes \2 quarter(s) of leave."),
        (r"^⚠ (.+) 挖走了 (.+)$", r"⚠ \1 poached \2."),
        (r"^挖角成功：(.+) 從(.+)加入，簽約金 ([\d.]+) 億$", r"Poaching succeeded: \1 joins from \2; signing fee NT$\3 hundred million."),
        (r"^挖角失敗：(.+) 婉拒了邀約$", r"Poaching failed: \1 declined the offer."),
    ]
    for pattern, replacement in patterns:
        if re.match(pattern, text):
            return re.sub(pattern, replacement, text)
    return text
