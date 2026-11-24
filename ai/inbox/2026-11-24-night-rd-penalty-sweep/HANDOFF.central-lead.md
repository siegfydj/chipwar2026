# 中央 Lead Agent 接手交接 — 2026-11-24-night-rd-penalty-sweep

## 0. 接手狀態與權限

擁有者已指示本任務改由中央 Lead Agent 統籌。原執行代理停止新增研究、停止模擬，不再要求擁有者以本地電腦執行。此交接僅封存既有成果，並不表示實驗已完成。保持 PR Draft，不 merge、不推 main、不修改任何既有檔案，不調整研發係數，不建議最終數值。後續執行與驗收由中央 Lead Agent 決定。

## 1. Git 識別與追蹤

| 欄位 | 值 |
| --- | --- |
| Repo | siegfydj/chipwar2026 |
| 原任務分支 / PR base | ai/codex-night-batch |
| 實驗原始碼 SHA（固定，不以移動中的分支 HEAD 替代） | `4061c34d8971b44f4ae8364d308aca2e52eb2797` |
| 原始交接單 | `ai/handoffs/2026-11-24-night-rd-penalty-sweep.md` |
| 成果分支 | ai/codex-night-rd-penalty-sweep-report |
| 交接前成果 HEAD | `4fee3c3cf7073a05b043a9c726ea0e9e84144b12` |
| 實測報告 commit | `7a890cbc8a7c5ed3b2489c0894469b60984fcba4` |
| PR | [#119](https://github.com/siegfydj/chipwar2026/pull/119)，open / draft / 未合併 |
| 專屬成果路徑 | `ai/inbox/2026-11-24-night-rd-penalty-sweep/` |

本交接文件的新增 commit SHA 可用 `git log -1 --format=%H -- ai/inbox/2026-11-24-night-rd-penalty-sweep/HANDOFF.central-lead.md` 取得；不應在同一個 commit 的文件內寫入該 commit 自身的 SHA。原任務分支在交接前已前進，PR 查詢的 base SHA 為 `006ccf35f2ffd1e52f80b4d3199898a90f7d5fea`，另一次分支讀取的 HEAD 為 `651237b0e14431375658ad39ca8279e460d66944`。不可據此推定兩次讀取的基準相同；本次沒有 rebase 或 merge，所有實測仍以固定來源 SHA 為準。

## 2. 已完成項目（實測，不是合成資料）

- 擁有者提供的 git archive ZIP 內嵌 SHA 與固定來源 SHA 一致，CRC 完整性檢查通過。
- 原測試 `python -m pytest -q tests/test_night_tools.py`：9 passed、2 warnings，6.38 秒；警告為 Python 3.13 multiprocessing fork deprecation，未發生測試失敗。
- 以原始 `tools/night_matrix.py` 執行係數 0.00、0.10、0.15、0.20、0.25、0.30、0.35；兩種偏移 none、mid；normal difficulty；`--workers 0`。
- 實測共 **8,960 / 16,800 局（53.33%）**。Competent 3,360 筆，Spam 5,600 筆；兩份 CSV 分別有 3,360、5,600 個唯一實驗鍵，未發現重複。
- 台積電 competent 完整 seed 1–100，每一係數每一偏移各 100 局；其餘七家公司 competent 各 seed 1–20；所有八家公司 spam 各 seed 1–50 已完成。
- Competent 已測結果：term 2,946、bankruptcy 403、delisting 11；Spam 5,600 筆全為 bankruptcy。
- 已完成批次的模擬 wall time：competent 215.42 秒、spam 19.18 秒，合計 234.60 秒（不含分析與其它 overhead）。Python 3.13.5、5 個可見 CPU，cgroup 有效配額約 4 cores。
- 0.35 基準：32/32 筆 seed 1 比對一致（8 公司 × 2 偏移 × 2 policy，排除 variant 欄後逐欄比較）。未找到完整 baseline matrix CSV，因此使用原交接單允許的直接引擎對照；不可宣稱已對照完整 200-seed baseline。
- A～E 部分實測報告已提交 `report.actual.partial.md`；A 與 C 樣本完整，其餘公司的 B／D／E 尚屬部分樣本。原 `report.md` 是較早的 blocked-run 記錄，保留不改；勿用該舊報告覆蓋實測進度。
- 台積電 competent 的 0.35 none / mid 失敗率 9/100 / 44/100；0.25 的 none / mid 為 5/100 / 11/100。這是觀測事實，並非採用係數的建議。

## 3. 原始資料保全與存取限制

**重要：實測報告與 checksum 清單已在 GitHub；所有原始 CSV、原始 log、續跑程式及來源 manifest 已完整保存在對話中的 checkpoint ZIP，並未提交原始 CSV/ZIP 至 GitHub。** 目前 GitHub 連接工具沒有由此 sandbox/對話附件直接上傳完整檔案的入口；本次只記錄實際保全位置，不聲稱原始檔已在 repo。中央 Lead 需取得同一份 checkpoint 附件才能無重跑接續。

- 原始碼附件：`chipwar2026-night.zip`，對話檔案 ID `file_0000000010d0821189ab3f8f02168844`，2,224,997 bytes，SHA-256 `b87a0769f1153496fc6e573064a94d7e3a9a1bed5b330fa0914209ee5cdaa238`。
- 實測 checkpoint 附件：`chipwar2026-rd-penalty-checkpoint.zip`，對話檔案 ID `file_00000000c6388209a44ffab815129603`，145,241 bytes，SHA-256 `e8f8d4c902e897800dd9757c0388e06c8f054d7c159c9e3a3078b3d4da14cd40`。
- 本次交接重新執行 ZIP CRC 與 manifest 比對，所有六份證據檔的 SHA-256 均符合，兩份 CSV 的資料列與唯一鍵數一致。
- ZIP 內均使用 `ai/inbox/2026-11-24-night-rd-penalty-sweep/` 相對路徑。附件 ID 是對話內的識別，不是 GitHub URL，也不保證其他獨立會話可直接存取；若 Lead 有檔案存取限制，應視為交接阻礙，不能把資料重建為猜測值。

| 檔案 | 內容 | SHA-256 |
| --- | --- | --- |
| files/competent.partial.csv | 3,360 真實列 | `867151de2d6af2dd17a24391a1a5ba154f38b387d7691839b3fb35f83e04d1e1` |
| files/spam.csv | 5,600 真實列 | `f6fc5f29fd0cbb987583e0ec78bfe35b8af0adc67210456ae6076a844fff105e` |
| files/summary.partial.md | 原工具摘要 | `8d3499051f66fa1486d86cf8ab27e012af8668f052f2611144789bbf4d5e945c` |
| files/baseline_check.json | 32/32 比對證據 | `629d5230ffd29432e9fc57a6dd29d59e6aaba31e9f0b9b89804af3ea0cf222a8` |
| files/baseline_tsmc_seed1.log | 直接模擬日誌 | `0b02d5b40c326fa711bb2282e4df140dd1295e06a25eb9afa620625ff8b9e456` |
| files/pytest.log | 原始測試日誌 | `af63cc78c6feb930c92eea43e97204b7dc7e5fe16386afb3afe35142b9284e7d` |
| resume_partial.py | 已有續跑工具，完整執行尚未測試 | `148590e53534251cef903bb7ae48a4659a4c2e88c4bad4387ed28d7dba59c761` |
| source_manifest.json | 124 個來源檔的 SHA-256 | `105c3a54bfbfc5d3436473791c44c8c9033664b8c30b567f38ad3ba810ecafba` |

另外 ZIP 包含 `checkpoint_manifest.json` 與 `report.actual.partial.md`。保留原始 ZIP 及上述所有檔案，不刪除、不修改既有資料。

## 4. 未完成事項 / 阻礙

- 尚缺其餘七家公司（umc、chartered、samsung、globalfoundries、smic、intel_foundry、startup）competent seed 21–100，7 係數 × 7 公司 × 2 偏移 × 80 seeds = **7,840 局**。
- 需要完成全 grid 去重、完整性驗證與跨執行環境 seed-1 replay，再輸出完整 competent.csv、summary.md 和 A～E 最終報告；完整 baseline matrix 若已由其他任務完成，Lead 可另行核對。
- 原先私有 repo 無法在 Python sandbox 直接 git clone（DNS），後由擁有者提供固定 SHA 的 ZIP 解決。完整運算未在原代理可用的單次執行時段完成。續跑程式已做唯讀 checkpoint 驗證，但完整續跑尚未實測；不能宣稱已通過。
- GitHub 原始 CSV 的寫回未完成（連接工具與 sandbox 檔案傳輸限制）；目前已用實測 ZIP、checksum 及 repo 內報告保存證據。
- 未完成前，不得以 20 seeds 的結果判斷其餘公司正式目標，不得將本 PR 視為完成研究。

## 5. 可重現指令（僅供中央 Lead Agent 接手，並非要求擁有者操作）

在隔離的執行環境建立固定 SHA 的原始碼副本，使用已驗證的兩個附件。從隔離工作目錄執行以下命令；`SOURCE_ZIP` 與 `CHECKPOINT_ZIP` 指向中央 Lead 實際取得的附件路徑。不要在已有工作或已提交成果的目錄直接覆蓋檔案。

```bash
# 以下僅供中央 Lead Agent 使用；原代理不再執行。
SOURCE_ZIP=/path/to/chipwar2026-night.zip
CHECKPOINT_ZIP=/path/to/chipwar2026-rd-penalty-checkpoint.zip
WORK=$(mktemp -d)
python -m zipfile -e "$SOURCE_ZIP" "$WORK"
python -m zipfile -e "$CHECKPOINT_ZIP" "$WORK"
cd "$WORK"
D=ai/inbox/2026-11-24-night-rd-penalty-sweep
python -B "$D/resume_partial.py" --validate-only
# 中央 Lead 接手、確認上述驗證通過後才執行：
python -B "$D/resume_partial.py"
```

續跑工具先驗證 124 個來源檔、既有六份證據 checksum 和完整 checkpoint keys，再執行原 pytest；跨環境重播 seed 1 的 224 局（7 係數 × 8 公司 × 2 偏移 × 2 policy）逐欄比較。若不一致立即停止，不合併不同 runtime 的資料。通過後以每批 10 seeds 補跑剩餘 7,840 局，保留完成批次，最後驗證 16,800 個唯一 keys。輸出 `files/competent.csv`、保留 `files/spam.csv`、新增 `files/summary.md`、`report.final.md`。原指令中 `--workers 0` 維持不變。

原交接完整掃描指令已在 `run.sh` 與原 handoff。若原始附件無法取得，由 Lead 決定後續處置；不要求擁有者本機補跑。不得自行調參、合併、推 main，或改動既有檔案。

## 6. 移交結論

**PARTIAL / HANDOFF TO CENTRAL LEAD — 原執行代理停止作業。** 本次僅新增交接文件；未啟動新模擬、未修改既有檔案、未 merge、未推 main。中央 Lead Agent 接手全部剩餘工作，PR #119 維持 Draft。
