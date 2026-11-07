import os
import json
import re
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("未設定 GEMINI_API_KEY 環境變數")

client = genai.Client(api_key=api_key)
output_dir = "chipwar/data"
os.makedirs(output_dir, exist_ok=True)

def clean_json_response(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()

def generate_json_file(filename: str, prompt: str):
    file_path = os.path.join(output_dir, filename)
    if os.path.exists(file_path):
        print(f"⏭️ 檔案已存在，跳過生成：{filename}")
        return

    print(f"🚀 開始自動生成：{filename}...")
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )
    cleaned_text = clean_json_response(response.text)
    parsed_json = json.loads(cleaned_text)

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(parsed_json, f, ensure_ascii=False, indent=2)
    print(f"✅ 成功寫入：{file_path}")

# 預設全自動批次佇列 (自動補齊缺少的資料庫)
DEFAULT_TASKS = {
    "events.json": """請為《晶片帝國 1987–2030》生成 21 個半導體隨機與歷史事件 JSON 陣列。欄位包含：id, year_triggered, name_zh, category ("geopolitics"|"disaster"|"tech_breakthrough"|"market_crash"), effect_target ("capital"|"yield"|"capacity"|"lead_time"), effect_value_percentage (float), description_zh (100字內)。僅輸出純 JSON 陣列。""",
    "rules_config.json": """請為《晶片帝國 1987–2030》生成第 10 輪遊戲核心規則與勝利條件 JSON 配置。包含：全遊戲總回合數 (176 季度)、三大勝利模式 (市值霸主、技術獨占、客戶滿意度)、季度固定開銷公式、市場市佔率分配演算法參數。僅輸出純 JSON 物件。"""
}

if __name__ == "__main__":
    input_filename = os.environ.get("INPUT_FILENAME", "").strip()
    input_prompt = os.environ.get("INPUT_PROMPT", "").strip()

    # 若沒有帶入自訂 Prompt，自動執行預設批次佇列
    if input_filename and input_prompt and input_filename not in ["economy_config.json", "output.json"]:
        generate_json_file(input_filename, input_prompt)
    else:
        print("📦 執行全自動批次佇列...")
        for filename, prompt in DEFAULT_TASKS.items():
            try:
                generate_json_file(filename, prompt)
            except Exception as e:
                print(f"❌ 生成 {filename} 失敗: {e}")

    print("🎉 批次作業處理完成！")
