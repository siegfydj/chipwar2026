#!/usr/bin/env python3
"""PR 合併後，把一行紀錄寫進 REQUIREMENTS.md 的「## 合併紀錄」（追蹤與日後審計用）。
只新增紀錄行：不改需求的狀態、驗收、證據。標準：llm-router docs/requirements-spec.md（v2.2）。
標題與描述是外部輸入：只當資料讀，不進 shell。"""
import json, os, re, sys, urllib.request

REQ = "REQUIREMENTS.md"
HEAD = "## 合併紀錄"
INTRO = ("> 由 GitHub Actions 在 PR 合併後自動追加，供追蹤與日後審計；只記錄，不代表需求已完成。"
         "需求狀態與證據仍以上方各條為準。\n")

def clean(s, n=80):
    s = re.sub(r"[\r\n|]+", " ", s or "").strip()
    return s[:n] if s else "無"

def reviewers(repo, num, token):
    if not token:
        return []
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/pulls/{num}/reviews?per_page=100",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
    except Exception:
        return []
    return sorted({x["user"]["login"] for x in data if x.get("state") == "APPROVED" and x.get("user")})

def build_line(pr, repo, token):
    body = pr.get("body") or ""
    ids = sorted(set(re.findall(r"\bR-\d{3,}\b", pr.get("title", "") + "\n" + body)))
    m = re.search(r"驗證者[:：]\s*([^\s）)\n]+)", body)
    verifier = m.group(1) if m and not set(m.group(1)) <= set("＿_") else "無"
    rv = reviewers(repo, pr["number"], token)
    date = (pr.get("merged_at") or "")[:10] or "無"
    merger = (pr.get("merged_by") or {}).get("login", "無")
    return (f"- {date}｜PR #{pr['number']}｜{clean(pr.get('title'))}｜需求: {', '.join(ids) or '無'}"
            f"｜作者: {clean((pr.get('user') or {}).get('login'), 40)}｜合併者: {clean(merger, 40)}"
            f"｜GitHub 審查: {', '.join(rv) or '無'}｜PR 填的驗證者: {clean(verifier, 40)}")

def apply(text, line, num):
    tag = f"｜PR #{num}｜"
    if tag in text:  # 重跑不重複
        return text
    if HEAD not in text:
        return text.rstrip("\n") + f"\n\n{HEAD}\n\n{INTRO}\n{line}\n"
    i = text.index(HEAD)
    nxt = re.search(r"^## ", text[i + len(HEAD):], re.M)
    end = i + len(HEAD) + nxt.start() if nxt else len(text)
    sec = text[i:end].rstrip("\n") + "\n" + line + "\n"
    return text[:i] + sec + ("\n" + text[end:] if nxt else "")

def main():
    ev = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
    pr = ev["pull_request"]
    if not pr.get("merged"):
        return 0
    if not os.path.exists(REQ):
        print("沒有 REQUIREMENTS.md，略過")
        return 0
    line = build_line(pr, os.environ.get("GITHUB_REPOSITORY", ""), os.environ.get("GITHUB_TOKEN"))
    old = open(REQ, encoding="utf-8").read()
    new = apply(old, line, pr["number"])
    if new != old:
        open(REQ, "w", encoding="utf-8", newline="\n").write(new)
        print("已追加：", line)
    return 0

if __name__ == "__main__":
    sys.exit(main())
