import os
import json
from google import genai

# 1. 取得環境變數中的 API Key
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("未設定 GEMINI_API_KEY 環境變數")

client = genai.Client(api_key=api_key)

# 2. 定義任務 Prompt
prompt = """
請針對 chipwar2026 專案目前的架構，確認所有 JSON 檔案符合 Schema 規範。
此腳本為 GitHub Actions 自動化測試範例。
"""

print("正在發送請求至 Gemini API...")

# 修正：更新為正確的模型名稱 (例如 gemini-2.5-flash 或 gemini-2.5-pro)
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
)

# 3. 確保輸出目錄存在並寫入結果
output_dir = "chipwar/data"
os.makedirs(output_dir, exist_ok=True)
output_file = os.path.join(output_dir, "last_action_run.log")

with open(output_file, "w", encoding="utf-8") as f:
    f.write(response.text)

print(f"執行完成，結果已寫入 {output_file}")
