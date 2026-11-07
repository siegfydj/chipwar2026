import os
import json
import re
import glob
from google import genai

# 1. 驗證 API Key
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("未設定 GEMINI_API_KEY 環境變數")

client = genai.Client(api_key=api_key)

TASKS_DIR = "chipwar/tasks"
OUTPUT_DIR = "chipwar/data"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def clean_json_response(raw_text: str) -> str:
    """清理 API 回傳可能包含的 Markdown Codeblock 標記"""
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()

def run_task_from_config(task_file: str):
    """讀取 tasks/ 目錄下的 JSON 任務檔並自動執行"""
    with open(task_file, "r", encoding="utf-8") as f:
        task_config = json.load(f)

    task_name = task_config.get("name", os.path.basename(task_file))
    prompt = task_config.get("prompt")
    target_filename = task_config.get("target_filename")

    if not prompt or not target_filename:
        print(f"⚠️ 跳過無效任務設定檔: {task_file} (缺少 prompt 或 target_filename)")
        return

    print(f"\n🚀 正在自動執行任務：[{task_name}] -> {target_filename}")

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt
    )

    json_content = clean_json_response(response.text)
    parsed_data = json.loads(json_content)

    output_path = os.path.join(OUTPUT_DIR, target_filename)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(parsed_data, f, ensure_ascii=False, indent=2)

    print(f"✅ 成功生成並寫入：{output_path}")

if __name__ == "__main__":
    print("🌟 啟動萬用自動化數據引擎 (Scanning chipwar/tasks/*.json)...")

    task_files = sorted(glob.glob(os.path.join(TASKS_DIR, "*.json")))
    if not task_files:
        print(f"⚠️ 在 {TASKS_DIR}/ 下未找到任何任務設定檔。")
    else:
        for task_file in task_files:
            try:
                run_task_from_config(task_file)
            except Exception as e:
                print(f"❌ 執行任務 {task_file} 失敗: {e}")
                raise e

    print("\n🎉 所有排程任務全數處理完畢！")
