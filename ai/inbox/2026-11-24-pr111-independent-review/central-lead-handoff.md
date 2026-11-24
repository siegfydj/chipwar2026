# 中央 Lead Agent 最終交接 — 2026-11-24

=== 回報 ===
任務: 2026-11-24-pr111-independent-review（含本對話後續夜間任務進度）
代理: chatgpt
狀態: 部分完成；交接完成後停止
完成項目: 原始碼審查、bundle 檢出、night tools 測試、PR #111 lint 與專項測試、F1/F2 實際重現、TSMC 40 局試跑、原始證據封存
未完成或不確定: 完整 pytest、T20、正式 19 個模擬分片、文件數據重現、F3–F5 額外實驗
需要審查的地方: F1/F2 阻擋；PR #111 不建議合併，交由中央 Lead 決定
附檔: files/tsmc-seeds1-5.csv、files/pr111-pytest-partial.log、files/pr111-old-v9.json.gz.b64
=== 回報結束 ===

## 1. 停止命令與責任

依擁有者最新指示，停止新增研究、模擬與測試，不要求擁有者使用本地電腦執行任何模擬。中央 Lead Agent 接手所有未完成事項。本次只封存既有成果及可重現指令；不改任何既有檔案、不開新 PR、不 merge、不推 main。最後清查未發現 chipwar / night_matrix / t20_compare / pytest 執行程序。

## 2. 版本與提交

| 項目 | 分支 / SHA |
|---|---|
| Repo | siegfydj/chipwar2026 |
| 本次交付分支 | ai/codex-night-batch |
| bundle 模擬基準 | 651237b0e14431375658ad39ca8279e460d66944 |
| bundle main 基準 | 764f74565a28228a9e8683dd5474d0abe350dd43 |
| PR #111 r030-rival-axis HEAD | be450908ff2bad31ed39de659117d597b483bd29 |
| PR #113 文件 PR-012 原查核 HEAD | b5e97315d8619ac22915f1d8f63eba6d13a2ae7b |
| PR #114 文件 PR-018 原查核 HEAD | 6f3d31e26843d72df639006fe1f67eb3f49da9dd |
| PR #111 原報告 | 20c1197121c355c0f0c48ca4fc13bc9d1c825aff |
| 文件合併報告 | df041b6151aea5b027d1d545d18e4e762609d412 |
| Review A/B/C 分片 | 624f77fd612b9e78a32b1d16efb2b59c778c31d7 / f2ae0cb25fb515f154451f5fef1cb88e1acf948c / e1188b267eb7d9790b505cd9603f937317965eac |
| Factcheck PR012/018 分片 | cd8721d7f93d9b556d11aab2391e3eb9a84cee0f / 651237b0e14431375658ad39ca8279e460d66944 |
| CSV 封存 | 02542e742687e6f99df3fa8f9f34b1d9049a5824 |
| pytest 日誌封存 | a3821de08d83308f42aa383b30a1d32876872abb |
| v9 fixture 封存 | 6cbe48c91e87440e2313d74b4c153815f9988706 |

bundle SHA-256: 7a7149d4e5f836f235d144d3ceec0031418d7bc81449926e2f3e3f2357297a0e。已檢出三份本地工作目錄，git rev-parse HEAD 分別與以上 main/night/PR111 一致，git status --short 無輸出。bundle 是固定快照，不代表接手時遠端 main/PR 最新版本。PR #111 在前次查詢仍 open、未合併；中央 Lead 接手時重新確認 HEAD。

## 3. 實測結果與證據強度

| 項目 | 結果 | 證據 |
|---|---|---|
| night tools pytest | 9 passed, 2 warnings in 6.60s | 上輪實際執行回報；未保存完整 stdout |
| PR #111 lint | Exit 0，3 項硬體年份資料警告 | 上輪實際執行回報；未保存完整 stdout |
| PR #111 rival-axis pytest | 48 passed in 2.70s | 上輪實際執行回報；未保存完整 stdout |
| PR #111 全量 pytest | 逾時；日誌至 86% 後另有 71 個點，無最終 summary | files/pr111-pytest-partial.log；不宣告全部通過 |
| T20 | 已嘗試、逾時，輸出目錄空白 | 無完整 comparison.json；不能宣告 PASS 或 FAIL |
| F1/F2 | 實際重現，見下 | 保存 v9 原始 fixture；反例 stdout 未保存 |
| TSMC baseline 小樣本 | 40 局 | files/tsmc-seeds1-5.csv；原檔逐位元驗證 |

作者原述 667 passed / lint 0 errors / T20 200/200 不等於本代理完整獨立驗收。CI run 45395539634 failure，job 138450204559 日誌取得 404，原因未確定。

### F1（阻擋）舊 v9 存檔語意漂移

chipwar/scenario.py:546–564、chipwar/engine.py:174–179、chipwar/save.py:19,91–95。main 建立 TSMC seed=2、offset=big 的 v9 存檔，PR #111 載入後 SMIC 時程改變：

| node | main | PR111 |
|---|---:|---:|
| 0.25um | 2002 | 2002.25 |
| 0.18um | 2003 | 2002.25 |
| 90nm | 2007 | 2007.75 |
| 7nm | 2022 | 2022.75 |

這是上一輪實際重現的值；保存原 fixture，供中央 Lead 再驗。未保存完整 stdout。F4 的同季例也由上述前兩節點展示，但目前非遞減規格允許同季，不自動判為 bug。

### F2（阻擋）損壞存檔的檢查

chipwar/scenario.py:454–457,528–538,555–556、chipwar/save.py:92–95。offset={"umc":10000} 與未知 ID 被接受；enter={"umc":10**500} 造成 OverflowError 而非 ActionError("save_invalid")。上一輪實際重現，未保存完整 traceback。F3 最短在場極端條件及 F5 測試空洞維持原報告的靜態分析，未額外實跑。GF 最終 pinned slot 上限亦待驗。

## 4. 已保存的真實資料

CSV 原始 40 列：TSMC，seed 1–5，4 offsets × 2 policies，variant=base，night SHA 651237b。每組 n=5，失敗定義 outcome != term。

| offset | competent 失敗/局數 | spam 失敗/局數 |
|---|---:|---:|
| none | 0/5 | 5/5 |
| small | 3/5 | 5/5 |
| mid | 3/5 | 5/5 |
| big | 2/5 | 5/5 |

只是試跑，不能作為正式平衡結論或 200-seed 驗收。正式合併時僅在同 SHA、同參數、重現性及唯一鍵確認後方可沿用，否則重跑。不得重複計數。

| 附檔 | 原始 SHA-256 | Git blob SHA（已回讀一致） |
|---|---|---|
| files/tsmc-seeds1-5.csv | fb471d8c858f6096e632ccdbbe5b6d62b8a628c758c40dc08acf16232118a22a | b01ad9bc5705c1318578b385887b99d70ad8142e |
| files/pr111-pytest-partial.log | 5dd4ab9e59aa533e59e7b33bd6d0f5760651b97ae301dca2fe0471baee0662fe | 97e3814dfce1619f75c8b942b7aa084ed1e3ab6c |
| files/pr111-old-v9.json.gz.b64 | 解碼後原 JSON: 01a3f3b9716613f8ca4b5365d16e89e4216d43ab8f0414907b14da394fdb735f | 9794d84f77527aba58c29873fdf82f1aba8e0d52 |

fixture 原始 12642 bytes，以 gzip + base64 無損封存，方便純文字 GitHub 介面提交；封存內容已比對原本產生的 encoded blob SHA。原 JSON Git blob SHA 45a61526013c0a991f78a6c6accceba0bdb0b056。

## 5. 供中央 Lead 執行的重現指令（本次只記錄，不執行）

先以各 SHA 建立隔離 worktree，以下在可存取 repo 的中央執行環境使用：

~~~bash
git worktree add --detach /tmp/chipwar-night-lead 651237b0e14431375658ad39ca8279e460d66944
git worktree add --detach /tmp/chipwar-main-lead 764f74565a28228a9e8683dd5474d0abe350dd43
git worktree add --detach /tmp/chipwar-pr111-lead be450908ff2bad31ed39de659117d597b483bd29
cd /tmp/chipwar-night-lead
python -m pytest -q tests/test_night_tools.py
python tools/night_matrix.py run --out /tmp/tsmc-seeds1-5.csv --seeds 1-5 --companies tsmc --offsets none,small,mid,big --policies competent,spam --workers 0
cd /tmp/chipwar-pr111-lead
python -m chipwar.lint
python -m pytest -q tests/test_rival_axis.py
python -m pytest -q
python tools/t20_compare.py --base-ref 764f74565a28228a9e8683dd5474d0abe350dd43 --out /tmp/chipwar-t20-lead
~~~

T20 以上為原比較基準；合併驗收需另確認當時 main 最新 SHA，不可偷換基準。單次工具逾時是本次未取得完整結果的原因。

F1 fixture 還原（先設定 FILE 為本交接目錄 files/pr111-old-v9.json.gz.b64 的絕對路徑）：

~~~bash
python -c 'import base64,gzip,sys,pathlib,hashlib; b=gzip.decompress(base64.b64decode(pathlib.Path(sys.argv[1]).read_bytes())); assert hashlib.sha256(b).hexdigest()=="01a3f3b9716613f8ca4b5365d16e89e4216d43ab8f0414907b14da394fdb735f"; pathlib.Path("/tmp/pr111-old-v9.json").write_bytes(b)' "$FILE"
~~~

在 main 與 PR111 兩個 worktree 各自執行同一段（下列為依原程式碼整理的可重現指令，交接時未再次執行）：

~~~bash
python - <<'PY'
import json
from chipwar.save import from_dict
with open("/tmp/pr111-old-v9.json") as f:
    e = from_dict(json.load(f))
r = next(r for r in e.rivals if r.id == "smic")
print({n:r.timeline[n] for n in ("0.25um","0.18um","90nm","7nm")})
PY
~~~

在 PR111 worktree 重現 F2：

~~~bash
python - <<'PY'
from chipwar.engine import SemiconductorEngine
from chipwar.save import to_dict, from_dict
for axis in ({"offset":{"umc":10000}}, {"exit":{"unknown-rival":1}}, {"enter":{"umc":10**500}}):
    d = to_dict(SemiconductorEngine(seed=2, company="tsmc", offset="mid"))
    d["world"]["axes"]["rivals"] = axis
    try:
        from_dict(d)
        print("ACCEPTED", list(axis))
    except Exception as e:
        print(type(e).__name__, str(e))
PY
~~~

## 6. 未完成工作與阻礙

- Baseline Matrix 8 片：12,800 局正式目標；僅 TSMC 40 局試跑保存，未完成正式分片統計及 5 列逐欄重現性驗收。
- Event Ablation 3 片：20,100 局；本代理無已完成 CSV。
- RD Penalty Sweep 8 片：16,800 局；本代理無已完成 CSV。
- 合計正式目標 49,700 局；40 局可否納入由中央 Lead 依同版本與重現性判斷，不宣告完成任何分片。
- Review A：全量 pytest/T20 未完成；B/C：F1/F2 已重現，F3/F5 等待進一步測試。原審查結論 CHANGES_REQUIRED。
- Factcheck PR012/018：原報告的數字重現仍未完成；同分支既有 [followup.md](../2026-11-24-docs-factcheck/followup.md) 記錄 C01 已取得 SEC 證據、[reproduce.py](../2026-11-24-docs-factcheck/reproduce.py) 為待執行探針。保留這些既有檔案，中央 Lead 採用最新 followup，不以拆分舊報告的 C01 待查狀態覆蓋。原 followup 的人工支援建議已被本次停止命令取代，不要求擁有者操作。
- 完整模擬指令、seed、統計規格以 ai/handoffs/2026-11-24-night-{matrix,ablation,rdsweep}-*.md 為準；本次不新增分片工作。
- 最初 git clone 因 DNS 失敗；使用者提供 bundle 後已解除程式碼取得障礙。剩餘是本環境單次執行時間、有限 CPU（上一輪觀察 5 個可見邏輯 CPU）、大量模擬與 CSV 傳輸；本次小樣本已成功經 GitHub API 無損回寫。GitHub Actions 舊 failure 日誌不可取得，原因未確認。
- 不需使用者再提供任何支援；中央 Lead 決定是否在其環境接續。

## 7. 原有交付索引

- [原 PR111 審查](report.md)
- [A](../2026-11-24-pr111-review-a/report.md) / [B](../2026-11-24-pr111-review-b/report.md) / [C](../2026-11-24-pr111-review-c/report.md)
- [原文件事實查核](../2026-11-24-docs-factcheck/report.md) / [PR012](../2026-11-24-factcheck-pr012/report.md) / [PR018](../2026-11-24-factcheck-pr018/report.md)

本檔是新增的最終接手說明；既有報告均保留原狀。中央 Lead 應將本檔的後續實測結果視為對舊報告的補充，而非直接修改舊報告。本代理在提交並確認回讀後停止。
