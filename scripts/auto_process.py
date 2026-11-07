import os
import json
import re
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("未設定 GEMINI_API_KEY 環境變數")

target_filename = os.environ.get("INPUT_FILENAME", "output.json").strip()
prompt_text = os.environ.get("INPUT_PROMPT", "").strip()

# 若檔名含有空格，自動提取最後的 json 檔名
if " " in target_filename and target_filename.endswith(".json"):
    target_filename = target_filename.split()[-1]
if not target_filename.endswith(".json"):
    target_filename += ".json"

if not prompt_text:
    raise ValueError("未傳入有效的 Prompt 需求指令！")

client = genai.Client(api_key=api_key)
output_dir = "chipwar/data"
os.makedirs(output_dir, exist_ok=True)

def clean_json_response(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()

print(f"🚀 開始執行零程式碼自動生成 (JSON Mode Enabled)：")
print(f"📄 目標檔案：{target_filename}")
print(f"📝 需求 Prompt：{prompt_text[:60]}...")

# 啟用 response_mime_type="application/json" 強制模型進行語法約束
response = client.models.generate_content(
    model="gemini-3.8-flash",
    contents=prompt_text,
    config=types.GenerateContentConfig(
        response_mime_type="application/json"
    )
)

cleaned_text = clean_json_response(response.text)

try:
    parsed_json = json.loads(cleaned_text)
except json.JSONDecodeError as e:
    print(f"❌ 原始回傳內容解析失敗:\n{cleaned_text}")
    raise e

file_path = os.path.join(output_dir, target_filename)
with open(file_path, "w", encoding="utf-8") as f:
    json.dump(parsed_json, f, ensure_ascii=False, indent=2)

print(f"✅ 成功寫入標準 JSON 檔案：{file_path}")
