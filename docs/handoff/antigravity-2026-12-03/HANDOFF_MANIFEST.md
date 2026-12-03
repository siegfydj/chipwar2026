# 換手清單（handoff.py export 產生；不要手改，改了紀錄就重跑 export）

產生時間：2026-12-03 08:25 +0000。接手的總監先跑 `handoff.py verify`；STALE 表示這份清單之後紀錄又變了。

## 派工紀錄
- NONE

## 還沒派出的草稿
- NONE

## 未關閉的待決事項
- OD-01
- OD-02
- OD-03
- OD-04

## 工作副本
- .. 的 ..：main @ 34d12fa0c262

## 沒 commit 的工作
- NONE

## 候選分支
- NONE

## 外部狀態
- PO_PAGE_URL: NONE reason=not_claude_desktop_no_artifact_db
- GUARDS.md: | 壓縮門檻 25 萬（`.claude/settings.local.json`） | 總監 | 未來 Claude Code/Desktop worktree 若無此檔會退回預設視窗（本 Antigravity 環境為 `NOT_VERIFIED`） | `python3 -I -X utf8 DIRECTOR/tools/setup_project_settings.py --repo . --config DIRECTOR/director_work.json`（印 `OK`）且 `git check-ignore -q .claude/settings.local.json`（exit 0） | `python3 -I -X utf8 DIRECTOR/tools/setup_project_settings.py --repo . --config DIRECTOR/director_work.json --apply` |
- GUARDS.md: | Git 本機排除規則（`.git/info/exclude`） | 總監 | `DIRECTOR/`、`CLAUDE.local.md`、`.claude/settings.local.json` 可能被意外 `git add` | `python3 -I -X utf8 DIRECTOR/tools/bootstrap_repo.py --repo . --add CLAUDE.local.md --check`（印 `BOOTSTRAP_REPO: DONE`） | `python3 -I -X utf8 DIRECTOR/tools/bootstrap_repo.py --repo . --add CLAUDE.local.md` |
- GUARDS.md: | 總監狀態與待決頁格式（`setup_check --strict`） | 總監 | 換手或恢復時狀態檔格式破損、待決項遺漏 | `python3 -I -X utf8 DIRECTOR/tools/setup_check.py --strict DIRECTOR`（exit 0） | 依 `setup_check.py` 輸出修正 `DIRECTOR_STATE.md`、`PO_PENDING.md`、`RESUME_STATE.md`、`director_work.json` |
- GUARDS.md: | `DIRECTOR/tools/` 工具完整性（v3.0.0） | 總監 | 工具遭意外改寫或遺失 | `python3 -I -X utf8 DIRECTOR/tools/install.py check --to DIRECTOR/tools`（印 `INSTALL_CHECK: PASS`） | `python3 -I -X utf8 /home/antigravity/siegfydj/director-work/tools/install.py install --to DIRECTOR/tools --rules /home/antigravity/siegfydj/director-work --execute` |
- GUARDS.md: | 總監 `RESUME_STATE.md` 格式與大小 | 總監 | 續航中斷無法無損接手 | `python3 -I -X utf8 DIRECTOR/tools/gate_check.py --resume DIRECTOR/RESUME_STATE.md`（exit 0） | 補齊頂部四行並依需要執行 `resume_archive.py` |
- ACTIVE_WORKSTREAMS.md: | 總監（Antigravity） | 總監 | NONE（建置期） | `DIRECTOR/RESUME_STATE.md` | `/home/antigravity/siegfydj/chipwar2026` (`main`) | inherit | medium | P0 | 執行中 |
- ACTIVE_WORKSTREAMS.md: | W-CW-ENGINE（草案） | Worker（引擎/規格/測試） | 待初衷卡鎖定後開立 | `../wt/WO-CW-001/RESUME_STATE.md` | `../wt/WO-CW-001` (`wt/WO-CW-001`) | inherit | medium | P1 | 草案 |
- ACTIVE_WORKSTREAMS.md: | W-CW-UI（草案） | Worker（BeOS Web UI） | 待初衷卡鎖定後開立 | `../wt/WO-CW-002/RESUME_STATE.md` | `../wt/WO-CW-002` (`wt/WO-CW-002`) | inherit | medium | P2 | 草案 |

## 紀錄檔
- BRIEF.md：6105 bytes sha256=3772af9dcbf618ee
- DECISION_REGISTER.md：4812 bytes sha256=a370aca9a1507aac
- RESUME_STATE.md：1987 bytes sha256=d0f8079b50f3ef03
- PO_PENDING.md：3804 bytes sha256=6790b773bd21d86e
- DIRECTOR_LOG.md：697 bytes sha256=642bb5a156a8edb1
- INDEX.md：878 bytes sha256=3af583b7c2c84e03
- DIRECTOR_STATE.md：3345 bytes sha256=a26727afd52c4d8c
- GUARDS.md：2069 bytes sha256=a0257cdd708f0f5c
- ACTIVE_WORKSTREAMS.md：920 bytes sha256=f7bad20730df1eb2

```json
{
 "format": "dw-handoff/1",
 "files": {
  "BRIEF.md": {
   "bytes": 6105,
   "sha256": "3772af9dcbf618eed114c8df2ce507704af5f6c944616d41712bb0b8e9dd09a2"
  },
  "DECISION_REGISTER.md": {
   "bytes": 4812,
   "sha256": "a370aca9a1507aac0d04471675778d740d551ccdeaac270924745dd50f506b62"
  },
  "RESUME_STATE.md": {
   "bytes": 1987,
   "sha256": "d0f8079b50f3ef036b601d45b40fbd6cd41c13413a776d92de0342fdbab4012d"
  },
  "PO_PENDING.md": {
   "bytes": 3804,
   "sha256": "6790b773bd21d86ec365e47d762dfa366d21dbf1eb93a820ea32cc255116affa"
  },
  "DIRECTOR_LOG.md": {
   "bytes": 697,
   "sha256": "642bb5a156a8edb1fc1ce4a801d62cc19220b552f5b02ac6c1823d9c0868a743"
  },
  "INDEX.md": {
   "bytes": 878,
   "sha256": "3af583b7c2c84e031fa928f6cbeef71b7fc54d1a296d8dc1423c1635243bd4bc"
  },
  "DIRECTOR_STATE.md": {
   "bytes": 3345,
   "sha256": "a26727afd52c4d8c03d00b345b138471885ebadd801012d70eabde1ff4211a6d"
  },
  "GUARDS.md": {
   "bytes": 2069,
   "sha256": "a0257cdd708f0f5c0fe5257d05189973449b2f6578c09bf729f184ca0adc1c96"
  },
  "ACTIVE_WORKSTREAMS.md": {
   "bytes": 920,
   "sha256": "f7bad20730df1eb295a9c1e0062a0e884b8f91acd290e661b3b5cca7da497ad3"
  }
 },
 "dispatches": [],
 "drafts": [],
 "open_items": [
  "OD-01",
  "OD-02",
  "OD-03",
  "OD-04"
 ],
 "repos": [
  {
   "path": "..",
   "main": "main",
   "worktrees": [
    {
     "path": "..",
     "head": "34d12fa0c26255f3c3c41a766f2845a9458b00dc",
     "branch": "main",
     "dirty": []
    }
   ],
   "candidates": [],
   "stashes": 0
  }
 ],
 "external": [
  "PO_PAGE_URL: NONE reason=not_claude_desktop_no_artifact_db",
  "GUARDS.md: | 壓縮門檻 25 萬（`.claude/settings.local.json`） | 總監 | 未來 Claude Code/Desktop worktree 若無此檔會退回預設視窗（本 Antigravity 環境為 `NOT_VERIFIED`） | `python3 -I -X utf8 DIRECTOR/tools/setup_project_settings.py --repo . --config DIRECTOR/director_work.json`（印 `OK`）且 `git check-ignore -q .claude/settings.local.json`（exit 0） | `python3 -I -X utf8 DIRECTOR/tools/setup_project_settings.py --repo . --config DIRECTOR/director_work.json --apply` |",
  "GUARDS.md: | Git 本機排除規則（`.git/info/exclude`） | 總監 | `DIRECTOR/`、`CLAUDE.local.md`、`.claude/settings.local.json` 可能被意外 `git add` | `python3 -I -X utf8 DIRECTOR/tools/bootstrap_repo.py --repo . --add CLAUDE.local.md --check`（印 `BOOTSTRAP_REPO: DONE`） | `python3 -I -X utf8 DIRECTOR/tools/bootstrap_repo.py --repo . --add CLAUDE.local.md` |",
  "GUARDS.md: | 總監狀態與待決頁格式（`setup_check --strict`） | 總監 | 換手或恢復時狀態檔格式破損、待決項遺漏 | `python3 -I -X utf8 DIRECTOR/tools/setup_check.py --strict DIRECTOR`（exit 0） | 依 `setup_check.py` 輸出修正 `DIRECTOR_STATE.md`、`PO_PENDING.md`、`RESUME_STATE.md`、`director_work.json` |",
  "GUARDS.md: | `DIRECTOR/tools/` 工具完整性（v3.0.0） | 總監 | 工具遭意外改寫或遺失 | `python3 -I -X utf8 DIRECTOR/tools/install.py check --to DIRECTOR/tools`（印 `INSTALL_CHECK: PASS`） | `python3 -I -X utf8 /home/antigravity/siegfydj/director-work/tools/install.py install --to DIRECTOR/tools --rules /home/antigravity/siegfydj/director-work --execute` |",
  "GUARDS.md: | 總監 `RESUME_STATE.md` 格式與大小 | 總監 | 續航中斷無法無損接手 | `python3 -I -X utf8 DIRECTOR/tools/gate_check.py --resume DIRECTOR/RESUME_STATE.md`（exit 0） | 補齊頂部四行並依需要執行 `resume_archive.py` |",
  "ACTIVE_WORKSTREAMS.md: | 總監（Antigravity） | 總監 | NONE（建置期） | `DIRECTOR/RESUME_STATE.md` | `/home/antigravity/siegfydj/chipwar2026` (`main`) | inherit | medium | P0 | 執行中 |",
  "ACTIVE_WORKSTREAMS.md: | W-CW-ENGINE（草案） | Worker（引擎/規格/測試） | 待初衷卡鎖定後開立 | `../wt/WO-CW-001/RESUME_STATE.md` | `../wt/WO-CW-001` (`wt/WO-CW-001`) | inherit | medium | P1 | 草案 |",
  "ACTIVE_WORKSTREAMS.md: | W-CW-UI（草案） | Worker（BeOS Web UI） | 待初衷卡鎖定後開立 | `../wt/WO-CW-002/RESUME_STATE.md` | `../wt/WO-CW-002` (`wt/WO-CW-002`) | inherit | medium | P2 | 草案 |"
 ]
}
```
