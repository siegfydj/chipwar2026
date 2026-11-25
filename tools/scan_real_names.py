#!/usr/bin/env python3
"""R-029 inventory: where do real company / person / product / source names appear?

Read-only. Scans git-tracked text files and prints (or writes) an inventory. It never touches game
state, data files or RNG, and is not part of the game build.

    python tools/scan_real_names.py --md out.md --csv out.csv --json out.json
    python tools/scan_real_names.py --check          # exit 1 if any real name is still found

Limits (stated in the report too):
  * Matching is by the alias table below plus names derived from chipwar/data. A real name that is
    in neither is not counted. Plain-string matching, so a few false positives are possible
    (words like "Cadence", ids like ``gf_drop_7nm`` are matched on purpose).
  * "real / fictional / generic" is Claude's judgement, except companies.json ``real`` and the
    executives.json flags (``historical``, ``based_on_real_person``, ``special``).
  * The sensitive-content list is a keyword co-occurrence heuristic, NOT a legal assessment.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "chipwar" / "data"

# The inventory, its CSV and the legal checklist describe the names themselves; they must not count as hits.
SELF_EXCLUDE_PREFIXES = ("tools/scan_real_names.py", "docs/handoff/R029_")

# Currency series: 378 KB of numbers, checked once to contain 0 alias hits, skipped for speed.
SCAN_SKIP = ("chipwar/data/fx_history.json",)

TEXT_EXT = {".py", ".json", ".md", ".html", ".txt", ".yml", ".yaml", ".toml", ".csv"}

# --- alias table -------------------------------------------------------------------------------
# alias syntax: plain  -> case-insensitive, must not touch letters/digits on either side
#               "=X"   -> case-sensitive
#               "re:.." -> raw regex (case-sensitive)
# kind: company | person | product | source | institution | ai_tool | fictional
C = "company"
ENTITIES: dict[str, tuple[str, str, list[str]]] = {
    # key: (kind, label, aliases)
    "tsmc": (C, "台積電 TSMC", ["TSMC", "台積電", "台積", "台灣積體電路"]),
    "umc": (C, "聯電 UMC", ["UMC", "聯電", "聯華電子"]),
    "chartered": (C, "特許半導體 Chartered", ["Chartered", "特許半導體"]),
    "samsung": (C, "三星 Samsung（含晶圓代工）", ["Samsung", "三星"]),
    "globalfoundries": (C, "格羅方德 GlobalFoundries", ["GlobalFoundries", "格羅方德", "格芯", "GF"]),
    "smic": (C, "中芯國際 SMIC", ["SMIC", "中芯"]),
    "intel": (C, "英特爾 Intel（含晶圓代工）", ["Intel", "英特爾"]),
    "ti": (C, "德州儀器 Texas Instruments", ["Texas Instruments", "德州儀器"]),
    "nxp": (C, "飛利浦／恩智浦 Philips/NXP", ["Philips", "NXP", "飛利浦", "恩智浦"]),
    "freescale": (C, "摩托羅拉／飛思卡爾 Motorola/Freescale", ["Motorola", "Freescale", "摩托羅拉", "飛思卡爾"]),
    "xilinx": (C, "賽靈思 Xilinx", ["Xilinx", "賽靈思"]),
    "altera": (C, "阿爾特拉 Altera", ["Altera", "阿爾特拉"]),
    "lattice": (C, "Lattice", ["Lattice"]),
    "s3": (C, "S3 Graphics", ["S3 Graphics"]),
    "trident": (C, "Trident", ["=Trident"]),
    "via": (C, "威盛 VIA", ["=VIA", "威盛"]),
    "sis": (C, "矽統 SiS", ["=SiS", "矽統"]),
    "qualcomm": (C, "高通 Qualcomm", ["Qualcomm", "高通"]),
    "nvidia": (C, "輝達 NVIDIA", ["NVIDIA", "輝達"]),
    "broadcom": (C, "博通 Broadcom", ["Broadcom", "博通"]),
    "ati": (C, "冶天科技 ATI", ["ATI", "冶天"]),
    "marvell": (C, "邁威爾 Marvell", ["Marvell", "邁威爾"]),
    "mediatek": (C, "聯發科 MediaTek", ["MediaTek", "聯發科"]),
    "amd": (C, "超微 AMD", ["AMD", "超微"]),
    "hisilicon": (C, "海思 HiSilicon", ["HiSilicon", "海思"]),
    "huawei": (C, "華為 Huawei", ["Huawei", "華為"]),
    "apple": (C, "蘋果 Apple", ["Apple", "蘋果"]),
    "google": (C, "谷歌 Google", ["Google", "谷歌"]),
    "amazon": (C, "亞馬遜 Amazon AWS", ["Amazon", "AWS", "亞馬遜"]),
    "ibm": (C, "IBM", ["=IBM"]),
    "hp": (C, "惠普 HP", ["=HP", "惠普"]),
    "cirrus": (C, "思睿邏輯 Cirrus Logic", ["Cirrus Logic", "思睿"]),
    "realtek": (C, "瑞昱 Realtek", ["Realtek", "瑞昱"]),
    "bitmain": (C, "比特大陸 Bitmain", ["Bitmain", "比特大陸"]),
    "vanguard": (C, "世界先進 Vanguard (VIS)", ["Vanguard", "世界先進"]),
    "psmc": (C, "力積電 PSMC", ["PSMC", "力積電", "Powerchip"]),
    "tower": (C, "高塔半導體 Tower Semiconductor", ["Tower Semiconductor", "高塔"]),
    "hua_hong": (C, "華虹 Hua Hong", ["Hua Hong", "華虹"]),
    "rapidus": (C, "拉比達斯 Rapidus", ["Rapidus", "拉比達斯"]),
    "nexchip": (C, "晶合集成 Nexchip", ["Nexchip", "晶合"]),
    "db_hitek": (C, "DB HiTek", ["DB HiTek"]),
    "foxconn": (C, "鴻海 Foxconn", ["Foxconn", "鴻海"]),
    "asml": (C, "艾司摩爾 ASML", ["ASML", "艾司摩爾"]),
    "amat": (C, "應用材料 Applied Materials", ["Applied Materials", "應用材料", "AMAT"]),
    "lam": (C, "科林研發 Lam Research", ["Lam Research", "科林研發"]),
    "tel": (C, "東京威力科創 Tokyo Electron", ["Tokyo Electron", "東京威力科創"]),
    "kla": (C, "科磊 KLA", ["=KLA", "科磊"]),
    "nikon": (C, "尼康 Nikon", ["Nikon", "尼康"]),
    "canon": (C, "佳能 Canon", ["Canon", "佳能"]),
    "shin_etsu": (C, "信越化學 Shin-Etsu", ["Shin-Etsu", "信越"]),
    "sumco": (C, "勝高 SUMCO", ["SUMCO", "勝高"]),
    "globalwafers": (C, "環球晶 GlobalWafers", ["GlobalWafers", "環球晶"]),
    "jsr": (C, "JSR", ["=JSR"]),
    "synopsys": (C, "新思科技 Synopsys", ["Synopsys", "新思"]),
    "cadence": (C, "益華電腦 Cadence", ["=Cadence", "益華"]),
    "arm": (C, "安謀 Arm", ["=Arm", "=ARM", "安謀"]),
    "itri": ("institution", "工研院 ITRI", ["ITRI", "工研院"]),
    # product / brand names (trademark-type)
    "p_euv_tools": ("product", "ASML／Nikon 機台型號（NXE、EXE、NSR-S、PAS、TWINSCAN）",
                    ["=NXE", "=EXE", "re:NSR-S\\d+[A-Z]*", "=PAS", "TWINSCAN"]),
    "p_chips": ("product", "晶片／產品品牌（Snapdragon、Zen、A8、A9、H100、RIVA…）",
                ["Snapdragon", "=Zen", "=A8", "=A9", "H100", "RIVA", "iPhone", "Pentium", "GeForce",
                 "Radeon", "Ryzen", "Opteron", "Athlon", "Xeon", "Exynos", "Kirin", "Blackwell"]),
    "p_packaging": ("product", "先進封裝品牌（CoWoS、InFO、GigaFab）", ["CoWoS", "=InFO", "GigaFab"]),
    # third-party publishers / data sources cited in basis / notes fields
    "s_publishers": ("source", "引用的第三方資料來源（YCharts、EDN、Gartner…）",
                     ["YCharts", "FinanceCharts", "=EDN", "EE Times", "Semico", "Morgan Stanley", "Wiley",
                      "=CMBI", "Gartner", "Dataquest", "RIETI", "The Information Network",
                      "Computer History", "TrendForce", "IC Insights", "Statista", "Bloomberg", "Reuters",
                      "Wikipedia", "Counterpoint", "=IDC", "Yole", "TechInsights", "Investopedia"]),
    "s_ai_tools": ("ai_tool", "開發過程提到的 AI 工具（Perplexity、Gemini、ChatGPT）",
                   ["Perplexity", "Gemini", "ChatGPT"]),
    # existing fictional template (shown so the owner can see what a replacement looks like)
    "apex": ("fictional", "Apex Foundry／新創晶圓廠（架空，不計入真實）", ["Apex Foundry", "新創晶圓廠"]),
}
GENERIC_CLIENTS = {"Crypto ASIC makers", "AI accelerator startups"}

# real people outside executives.json that the repo's own notes mention
EXTRA_PERSONS = {
    "p_gou": ("person", "郭台銘 Terry Gou（#92 文件提及，未入歷史 23）", ["郭台銘", "Terry Gou"]),
    "p_musk": ("person", "（遮字致敬）原名還原形式 — Musk", ["Musk", "馬斯克"]),
    "p_jensen": ("person", "（遮字致敬）原名還原形式 — Jensen Huang", ["Jensen Huang", "黃仁勳"]),
    "p_lisasu": ("person", "（遮字致敬）原名還原形式 — Lisa Su", ["Lisa Su", "蘇姿丰"]),
    "p_cook": ("person", "（遮字致敬）原名還原形式 — Tim Cook", ["Tim Cook", "庫克"]),
    "p_son": ("person", "（遮字致敬）原名還原形式 — Masayoshi Son", ["Masayoshi Son", "孫正義"]),
}

SENSITIVE_ZH = ["訴訟", "侵權", "盜", "賄", "洩密", "罰款", "調查", "起訴", "制裁", "禁令", "出口管制",
                "管制", "挖角", "倒閉", "破產", "醜聞", "污染", "裁員", "背叛", "壟斷", "反托拉斯"]
SENSITIVE_EN = ["lawsuit", "infring", "bribe", "fine", "theft", "steal", "espionage", "bankrupt",
                "scandal", "sanction", "export ban", "export control", "poach", "antitrust", "layoff"]

GROUPS = ["data", "code", "web", "tests", "tools", "docs"]


def group_of(rel: str) -> str:
    if rel.startswith("chipwar/data/"):
        return "data"
    if rel.startswith("chipwar/"):
        return "code"
    if rel.startswith("web/"):
        return "web"
    if rel.startswith("tests/"):
        return "tests"
    if rel.startswith(("tools/", "scripts/", ".github/")):
        return "tools"        # build, CI and helper scripts
    return "docs"  # docs/, ai/, root markdown


def compile_alias(alias: str) -> re.Pattern:
    if alias.startswith("re:"):
        return re.compile(alias[3:])
    flags = 0
    if alias.startswith("="):
        alias = alias[1:]
    else:
        flags = re.IGNORECASE
    if re.fullmatch(r"[\x00-\x7f]+", alias):
        return re.compile(r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])", flags)
    return re.compile(re.escape(alias))


def tracked_text_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    files = []
    for rel in out.splitlines():
        if rel.startswith(SELF_EXCLUDE_PREFIXES) or rel in SCAN_SKIP:
            continue
        if Path(rel).suffix.lower() in TEXT_EXT and (ROOT / rel).is_file():
            files.append(rel)
    return sorted(files)


def load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def derive_roles() -> tuple[dict[str, set[str]], list[dict]]:
    """Which role-files mention which names, straight from the data files."""
    roles: dict[str, set[str]] = defaultdict(set)

    def add(role, *vals):
        for v in vals:
            if isinstance(v, str) and v:
                roles[role].add(v.lower())

    new_entities: list[dict] = []
    for c in load("companies.json"):
        add("可選公司" if c.get("real") else "可選公司（架空）", c["id"], c["name_zh"], c["name_en"])
    for r in load("competitors.json")["rivals"]:
        add("競爭者", r["id"], r["name"])
    add("競爭者", load("competitors.json")["settings"]["tsmc_rival"]["name"])
    for c in load("clients.json"):
        if c["name"] in GENERIC_CLIENTS:
            continue
        add("客戶", c["name"], *c["name"].split("/"))
    for s in load("suppliers.json"):
        add("供應商", s["id"], s["name_zh"], s["name_en"])
    for s in load("litho.json")["suppliers"]:
        add("微影供應商", s["id"], s["name_zh"])
    for d in load("directory.json"):
        add("企業名錄", d["id"], d["name_zh"], d["name_en"])
    for o in load("order_battles.json"):
        add("訂單戰鬥", o["customer"], *o["contenders"])
    for x in load("committee.json"):
        add("採購委員會", x["customer"], *x["customer"].split("/"))
    return roles, new_entities


def _role_match(alias: str, name: str) -> bool:
    """A role-file name belongs to an entity if it equals or contains one of its aliases."""
    if alias == name:
        return True
    if re.fullmatch(r"[\x00-\x7f]+", alias):
        return len(alias) >= 3 and re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", name) is not None
    return len(alias) >= 2 and alias in name


def build_registry():
    """Return list of entity dicts: key, kind, label, status, aliases, patterns, roles."""
    entities = {k: {"key": k, "kind": v[0], "label": v[1], "aliases": list(v[2])} for k, v in ENTITIES.items()}
    ex = load("executives.json")["executives"]
    for e in ex:
        hist, real, special = bool(e.get("historical")), bool(e.get("based_on_real_person")), bool(e.get("special"))
        if not (hist or real):
            continue
        masked = "*" in (e["name_en"] + e["name_zh"]) or "〇" in e["name_zh"]
        names = [n for n in {e["name_zh"], e["name_en"]} if n]
        entities[e["id"]] = {
            "key": e["id"], "kind": "person",
            "label": f'{e["name_zh"]} / {e["name_en"]}',
            "aliases": ["=" + n if masked else n for n in names],
            "status": "real（遮字致敬）" if masked else "real（史實全名）",
            "home": e.get("home"),
        }
    for k, v in EXTRA_PERSONS.items():
        entities[k] = {"key": k, "kind": v[0], "label": v[1], "aliases": list(v[2])}
    roles, _ = derive_roles()
    for e in entities.values():
        e.setdefault("status", {"fictional": "fictional（架空）", "ai_tool": "第三方名稱（開發註記）",
                                "source": "第三方名稱（資料來源）", "product": "real（商標／型號，Claude 判斷）",
                                "institution": "real（Claude 判斷）"}.get(e["kind"], "real（Claude 判斷）"))
        lowered = {a.lstrip("=").lower() for a in e["aliases"] if not a.startswith("re:")}
        lowered |= {e["key"]}
        e["roles"] = sorted(r for r, names in roles.items()
                            if e["kind"] in ("company", "institution", "fictional")
                            and any(_role_match(a, n) for a in lowered for n in names))
        e["patterns"] = [compile_alias(a) for a in e["aliases"]]
    return list(entities.values()), roles


def strings_with_label(obj, label=""):
    if isinstance(obj, str):
        yield label, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from strings_with_label(v, f"{label}.{k}" if label else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            tag = v.get("id") or v.get("name") or v.get("title") or i if isinstance(v, dict) else i
            yield from strings_with_label(v, f"{label}[{tag}]")


def scan(entities):
    files = tracked_text_files()
    hits = {e["key"]: Counter() for e in entities}      # key -> file -> n
    sensitive = []
    for rel in files:
        text = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        for e in entities:
            n = sum(len(p.findall(text)) for p in e["patterns"])
            if n:
                hits[e["key"]][rel] += n
        if group_of(rel) == "data" and rel.endswith(".json"):
            try:
                obj = json.loads(text)
            except ValueError:
                continue
            for label, s in strings_with_label(obj):
                for sent in re.split(r"(?<=[。！？；;.!?])\s*", s):
                    zh = [w for w in SENSITIVE_ZH if w in sent]
                    en = [w for w in SENSITIVE_EN if w in sent.lower()]
                    if not (zh or en):
                        continue
                    ents = [e["key"] for e in entities
                            if e["kind"] in ("company", "person", "institution")
                            and any(p.search(sent) for p in e["patterns"])]
                    if ents:
                        sensitive.append({"file": rel, "where": label, "entities": ents,
                                          "keywords": zh + en, "text": sent.strip()[:140]})
    return files, hits, sensitive


def summarize(entities, hits):
    rows = []
    for e in entities:
        by_group = Counter()
        for rel, n in hits[e["key"]].items():
            by_group[group_of(rel)] += n
        top = hits[e["key"]].most_common(3)
        rows.append({
            "key": e["key"], "kind": e["kind"], "label": e["label"], "status": e["status"],
            "roles": "、".join(e["roles"]), "home": e.get("home") or "",
            "total": sum(hits[e["key"]].values()), "files": len(hits[e["key"]]),
            **{f"hits_{g}": by_group.get(g, 0) for g in GROUPS},
            "top_files": "; ".join(f"{f} ({n})" for f, n in top),
        })
    return rows


def is_real(row) -> bool:
    return row["status"].startswith("real") or row["kind"] in ("company", "person", "product")


def write_csv(rows, path):
    cols = ["kind", "key", "label", "status", "roles", "total", "files"] + [f"hits_{g}" for g in GROUPS] + \
           ["top_files", "owner_decision", "notes"]
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["kind"], -r["total"])):
            w.writerow({**r, "owner_decision": "", "notes": ""})


SHIPPED = ("data", "code", "web")          # tools/build_web.py ships chipwar/ (code + data) and web/
NOT_SHIPPED = ("tests", "tools", "docs")


def _sh(r) -> int:
    return sum(r[f"hits_{g}"] for g in SHIPPED)


def _ns(r) -> int:
    return sum(r[f"hits_{g}"] for g in NOT_SHIPPED)


def _git_head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def write_md(path, entities, rows, payload, files):
    ex = load("executives.json")["executives"]
    masked = [e for e in ex if e.get("based_on_real_person") and not e.get("historical")]
    hist = [e for e in ex if e.get("historical")]
    fictional = [e for e in ex if not (e.get("historical") or e.get("based_on_real_person"))]
    by_key = {r["key"]: r for r in rows}
    reals = [r for r in rows if r["kind"] in ("company", "person", "product")]
    L = []
    w = L.append
    w("# R-029 真實公司與人名盤點")
    w("")
    w(f"> 由 `tools/scan_real_names.py` 產生；產生時的 HEAD 是 `{_git_head()}`，掃描對象是工作樹中 git 追蹤或已暫存的 {payload['scanned_files']} 個文字檔。"
      "可重跑：`python tools/scan_real_names.py --md … --csv … --json …`。")
    w("> **這是盤點，不是處理方案，也不是法律意見。** 處理方式（改名、架空化、取得授權、保留）尚未決定，由擁有者決定。")
    w("> 「真實／架空」是 Claude 的判斷（只有 companies.json 的 `real` 與 executives.json 的旗標是資料本身的標記），請擁有者確認。")
    w("")
    w("## 1. 摘要")
    w("")
    w("「隨遊戲發布」指 `tools/build_web.py` 輸出的內容：`chipwar/`（程式與資料）、`web/`。測試、工具、文件不進建置輸出，"
      "但仍在 repo 裡（若 repo 日後公開，這些也會公開）。")
    w("")
    w("| 類別 | 名單數（有命中） | 隨遊戲發布命中 | 不發布命中 |")
    w("|---|---|---|---|")
    for kind, name in (("company", "真實公司"), ("person", "真實人名"), ("product", "商標／型號（類別彙總）"),
                       ("institution", "機構"), ("source", "第三方資料來源（類別彙總）"),
                       ("ai_tool", "AI 工具名（開發註記）")):
        rs = [r for r in rows if r["kind"] == kind]
        w(f"| {name} | {len(rs)}（{sum(1 for r in rs if r['total'])}） | {sum(_sh(r) for r in rs)} | {sum(_ns(r) for r in rs)} |")
    w("")
    w("命中數是字串比對次數，同時包含顯示文字與識別碼（例如公司 id `tsmc`），不等於玩家看到幾次。")
    w("")
    w("## 2. 公司")
    w("")
    comp = sorted([r for r in rows if r["kind"] == "company"], key=lambda r: -r["total"])
    w("| 名稱 | 在遊戲資料中的角色 | 發布：資料／程式／網頁 | 不發布：測試／工具／文件 | 檔案數 |")
    w("|---|---|---|---|---|")
    for r in comp:
        w(f"| {r['label']} | {r['roles'] or ('（無命中）' if not r['total'] else '（不在名單檔，只出現在敘述文字）')} | {r['hits_data']}／{r['hits_code']}／{r['hits_web']} "
          f"| {r['hits_tests']}／{r['hits_tools']}／{r['hits_docs']} | {r['files']} |")
    w("")
    w("已有的架空範本：`companies.json` 的 `startup`（Apex Foundry／新創晶圓廠，`real: false`）。"
      "`real` 旗標目前只是資料標記，程式沒有讀它；公司層級沒有類似高管的隱藏開關。")
    w("")
    w("## 3. 人物")
    w("")
    w(f"`executives.json` 共 {len(ex)} 位：史實全名 **{len(hist)}** 位、遮字的真人致敬 **{len(masked)}** 位、架空 **{len(fictional)}** 位"
      f"（其中 `special` 的原創角色 {sum(1 for e in fictional if e.get('special'))} 位）。")
    w("")
    w("- 架空的 " + str(len(fictional)) + " 位名字是否碰巧與真人相同，**沒有**查證。")
    w("- 現有開關：`config.json` 的 `executives.special_characters=false` 會把所有 `special` 角色（史實 23＋遮字 5＋原創 1）從名單拿掉；"
      "`people_mode=fictional` 只改變起始公司與職位，**名字不變**。高管系統本身預設關閉，網頁沒有開啟介面。")
    w("- 開關只影響遊戲名單；`web/art/` 的 23 張肖像、manifest 與 `preview.html` 圖庫不受影響，照常隨建置輸出。")
    w("- 遮字致敬名的還原形式（Musk、Tim Cook、Masayoshi Son 等）在資料與網頁中沒有出現；Jensen Huang、Lisa Su 只出現在文件。")
    w("")
    w("| 編號 | 名稱 | 狀態 | 所屬公司 | 發布：資料／程式／網頁 | 不發布：測試／工具／文件 |")
    w("|---|---|---|---|---|---|")
    for r in sorted([r for r in rows if r["kind"] == "person"], key=lambda r: r["key"]):
        w(f"| {r['key']} | {r['label']} | {r['status']} | {r.get('home') or ''} | {r['hits_data']}／{r['hits_code']}／{r['hits_web']} "
          f"| {r['hits_tests']}／{r['hits_tools']}／{r['hits_docs']} |")
    w("")
    portraits = len(list((ROOT / "web" / "art" / "portraits").glob("*.webp")))
    manifest = json.loads((ROOT / "web" / "art" / "chibi_character_manifest.json").read_text(encoding="utf-8"))
    extras = manifest.get("extra_approved_unmapped_portraits", [])
    w(f"肖像：`web/art/portraits/` 有 {portraits} 張 WebP，對應史實 {len(hist)} 位（以 `exec_` 編號命名，檔名不含人名）。"
      "人名在 `web/` 只出現於 `web/art/chibi_character_manifest.json`；`preview.html` 圖庫執行時才從 manifest 讀取。")
    if extras:
        w("")
        w("manifest 的 `extra_approved_unmapped_portraits` 另有 " + str(len(extras)) + " 筆不在 23 位內的真人："
          + "、".join(f"{x['name_zh']} {x['name_en']}（`portrait_status`＝`{x.get('portrait_status')}`）" for x in extras)
          + "；`preview.html` 的提示文字也直接寫出其中的人名。這是 #92 合併後已在 main 的內容。")
    w("")
    w("## 4. 商標／型號、第三方資料來源、AI 工具")
    w("")
    for r in rows:
        if r["kind"] in ("product", "source", "ai_tool", "institution"):
            w(f"- **{r['label']}**：發布 {_sh(r)}／不發布 {_ns(r)}（{r['files']} 個檔）")
    w("")
    urls = {}
    for f in sorted(DATA.glob("*.json")):
        n = len(re.findall(r"https?://", f.read_text(encoding="utf-8")))
        if n:
            urls[f.name] = n
    w("資料檔內附的第三方來源連結（隨遊戲發布）：" + "、".join(f"{k} {v}" for k, v in urls.items()) + "。")
    w("")
    w("## 5. 命中最多的檔案（公司、人名、商標型號合計）")
    w("")
    per_file = Counter()
    for e in entities:
        if e["kind"] in ("company", "person", "product", "institution"):
            for f, n in payload["_hits"][e["key"]].items():
                per_file[f] += n
    w("| 檔案 | 命中 | 隨遊戲發布 |")
    w("|---|---|---|")
    for f, n in per_file.most_common(25):
        w(f"| `{f}` | {n} | {'是' if group_of(f) in SHIPPED else '否'} |")
    w("")
    w(f"有命中的檔案 {len(per_file)} 個，其中隨遊戲發布 {sum(1 for f in per_file if group_of(f) in SHIPPED)} 個。")
    w("")
    w("## 6. 結構性依賴（處理方式會牽動的地方）")
    w("")
    code_files = Counter()
    for e in entities:
        if e["kind"] == "company":
            for f, n in payload["_hits"][e["key"]].items():
                if group_of(f) in ("code", "tests"):
                    code_files[f] += n
    w("真實公司 id（`tsmc`、`umc`…）同時是程式與測試的鍵值。命中最多的程式與測試檔：")
    w("")
    for f, n in code_files.most_common(10):
        w(f"- `{f}`：{n}")
    w("")
    w("存檔也記公司 id（`save.py` 寫入 `company`，讀不到時預設 `tsmc`），所以改 id 需要同時考慮舊存檔相容。")
    w("")
    w("## 7. 敏感內容候選（關鍵字比對，不是法律判斷）")
    w("")
    w("條件：同一句同時含「已登錄的真實公司／人名」與敏感關鍵字（訴訟、侵權、出口管制、挖角、壟斷、lawsuit…），只掃隨遊戲發布的 `chipwar/data/`。"
      "多數事件文字已用泛稱（例如 `rand_patent_lawsuit` 寫「外國競爭同業」、`huawei_export_ban` 寫「特定大客戶」），"
      "但 `huawei_export_ban` 的事件 id 仍含真實名稱。")
    w("")
    if payload["sensitive"]:
        for s in payload["sensitive"][:40]:
            w(f"- `{s['file']}` `{s['where']}`（{'、'.join(s['entities'])}；{'、'.join(s['keywords'])}）：{s['text']}")
    else:
        w("（無）")
    w("")
    w("## 8. 盤點限制")
    w("")
    w("- 只計入別名表與資料檔衍生的名稱；不在表內的真實名稱不會被數到（已用英文專有名詞頻率掃描補過一輪，但中文人名沒有做自動探索）。")
    w("- 文件裡的研究筆記（`docs/handoff/incoming/` 等）另外提到的真人沒有逐一列出。")
    w("- 字串比對有少量誤判可能（例如大寫 `Cadence`、縮寫 `GF`）。")
    w("- 夾在英數字之間的名稱不會被數到，例如網址路徑 `…/asml99-1.htm`、`nikonprecision.com`；資料檔內的來源連結另在第 4 節按檔案統計。")
    w("- 沒有檢查圖片內容、字型、音訊、程式註解之外的外部資源；肖像是否像真人屬於擁有者與法務的判斷。")
    w("- 沒有判斷任何內容是否違法，也沒有判斷哪些名稱需要處理。")
    w("")
    w("## 9. 擁有者決策欄")
    w("")
    w("同名 CSV 檔有 `owner_decision`、`notes` 兩欄（空白），每個名單項一列。建議填：改名／架空化／取得授權／保留／待法務。")
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json")
    ap.add_argument("--csv")
    ap.add_argument("--md")
    ap.add_argument("--check", action="store_true", help="exit 1 if any real name is still found")
    args = ap.parse_args(argv)
    entities, roles = build_registry()
    files, hits, sensitive = scan(entities)
    rows = summarize(entities, hits)
    payload = {"scanned_files": len(files), "entities": rows, "sensitive": sensitive,
               "files_hits": {rel: n for rel, n in sum((h for h in hits.values()), Counter()).items()}}
    if args.json:
        Path(args.json).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.csv:
        write_csv(rows, args.csv)
    if args.md:
        write_md(args.md, entities, rows, {**payload, "_hits": hits}, files)
    real_hits = sum(r["total"] for r in rows if is_real(r) and r["kind"] in ("company", "person", "product"))
    print(f"scanned {len(files)} files, {len(rows)} entities, real-name hits {real_hits}, "
          f"sensitive-candidate sentences {len(sensitive)}")
    if args.check and real_hits:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
