import os
import json
import re
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("未設定 GEMINI_API_KEY 環境變數")

target_filename = os.environ.get("INPUT_FILENAME", "output.json").strip()
prompt_text = os.environ.get("INPUT_PROMPT", "").strip()

# 如果輸入的檔名包含 Issue 標題格式（例如 "[GENERATE] economy.json"），自動清理檔名
if " " in target_filename and target_filename.endswith(".json"):
    target_filename = target_filename.split()[-1]
if not target_filename.endswith(".json"):
    target_filename += ".json"

if not prompt_text:
    raise ValueError("未傳入未傳入有效的 Prompt 需求指令！")

client = genai.Client(api_key=api_key)
output_dir = "chipwar/data"
os.makedirs(output_dir, exist_ok=True)

def clean_json_response(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()

print(f"🚀 開始執行零程式碼自動生成：")
print(f"📄 目標檔案：{target_filename}")
print(f"📝 需求 Prompt：{prompt_text[:60]}...")

response = client.models.generate_content(
    model="gemini-3.8-flash",
    contents=f"{prompt_text}\n\n注意：請僅輸出標準語法 JSON 內容，不要包含 markdown codeblock 或任何額外文字。"
)

cleaned_text = clean_json_response(response.text)
parsed_json = json.loads(cleaned_text)

file_path = os.path.join(output_dir, target_filename)
with open(file_path, "w", encoding="utf-8") as f:
    json.dump(parsed_json, f, ensure_ascii=False, indent=2)

print(f"✅ 成功寫入檔案：{file_path}")
