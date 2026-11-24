# 2026-11-24-night-event-ablation — 部分完成回報

## 執行來源與限制

- **原交接單讀取版本**：`ai/codex-night-batch` commit `4061c34d8971b44f4ae8364d308aca2e52eb2797`。
- **分支後續變更**：執行期間 `ai/codex-night-batch` 前進到 `006ccf35f2ffd1e52f80b4d3199898a90f7d5fea`，原交接單已被移除，改拆成 `night-ablation-tsmc`、`night-ablation-umc`、`night-ablation-startup`。本檔依使用者明確指定的**原三公司交接單**記錄，不冒充已完成新拆分任務。
- **實測耗時**：未開始三公司的遊戲模擬，故無實測耗時。
- **本次模擬局數**：`0 / 20,100`；沒有任何真實消融失敗率資料。
- **阻礙**：本會話可用的 GitHub 連線能讀寫私有儲存庫，但本機 Python 執行容器無法存取或 clone 該私有儲存庫；容器未預載程式碼與資料。為避免猜測，未產生假 CSV、假排名、假摘要。

## 已查驗

1. 已閱讀指定的原交接單及 `tools/night_event_ablation.py`、`tests/test_night_tools.py`，確認 67 個變體、3 公司、每變體 seeds 1–100、`--workers 0`、節點軸預設關閉。
2. 原 commit `4061c34d...` 關聯的 [GitHub Actions run #466](https://github.com/siegfydj/chipwar2026/actions/runs/45403445711) 顯示 `Run test suite` 步驟 **success**。這是既有 CI 的完整測試套件，不等於本會話親自執行 `python -m pytest -q tests/test_night_tools.py`；亦不代表已執行消融模擬。
3. 附上標準函式庫版 `generate_report.py`，在收到完整 CSV 時會檢查：各公司 67 變體（`fixed` 43、`window` 22、兩個對照）、每變體 seeds 1–100、公司/offset/policy 一致，才輸出三家公司全部排名、跨公司門檻、`__all__` / `__none__`、單一事件差距、`intel_audit`。
4. 本地用**合成測試資料**（非遊戲結果）各 6,700 行測過報告生成與缺少 seed 時拒絕輸出。只驗證報表處理邏輯，不可當作任何遊戲實測數字。

## 未完成的實測報表項目

| 項目 | tsmc | umc | startup |
|---|---|---|---|
| `python -m pytest -q tests/test_night_tools.py` 於本次實際 checkout 執行 | 未執行 | 未執行 | 未執行 |
| `ablation_mid_*.csv`（預期各 6,700 筆） | 未產生 | 未產生 | 未產生 |
| `summary_*.md` | 未產生 | 未產生 | 未產生 |
| 67 變體排名、樣本數與 ≥10 pp 標記 | 無實測值 | 無實測值 | 無實測值 |
| `__all__`、`__none__` 失敗率 | 無實測值 | 無實測值 | 無實測值 |
| 單一事件增加總和與 `__all__` 差值 | 無實測值 | 無實測值 | 無實測值 |
| `intel_audit` 結果 | 無實測值 | 無實測值 | 無實測值 |

跨公司同時 ≥10 pp、只在一家公司 ≥10 pp 的事件亦**尚無可計算數據**。

## 可重現的執行入口（未在本會話執行）

在已經 checkout 專案、具備原始 Python 檔案的環境，從任意目錄執行：

```bash
bash ai/inbox/2026-11-24-night-event-ablation/run.sh
```

`run.sh` 先執行原要求的 pytest，之後三家公司依序各跑 `tools/night_event_ablation.py run ... --offset mid --company <company> --seeds 1-100 --workers 0`，再產生原生 `summary_*.md` 及獨立的實測 `report_generated.md`，不覆寫本份部分完成回報。原始資料一律置於本任務路徑 `files/`；報告生成程式在完整性檢查失敗時拒絕輸出，避免把部分執行誤報為完成。

**統計說明**：實測報告將依相對 `__none__` 的失敗率增加百分點降序排列；≥10 pp 是標記門檻。n=100 時單一失敗率標準誤約 5 pp，10 pp 約兩個標準誤。此處沒有據此推定任何事件通過門檻。

## 需要審查

- 由於原交接單在分支更新中已拆為三片，需確認此原三公司交付是否仍需要；本檔不與拆分後三份任務混淆。
- 必須在可取得完整私有 repo、且能執行 Python 的環境重新執行原工具，才可採納排名或統計結論。
