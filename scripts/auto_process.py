import os
import json
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("未設定 GEMINI_API_KEY 環境變數")

client = genai.Client(api_key=api_key)

prompt = """
請為半導體模擬經營遊戲《晶片帝國：半導體商戰 1987–2030》（chipwar2026）生成第 7 輪公司目錄 Batch 3：設備與材料供應商（Suppliers）。

包含以下 14 家全球半導體關鍵供應商：
1. asml (艾司摩爾 - 微影設備)
2. amat (應用材料 - 薄膜/蝕刻/離子植入)
3. lam_research (科林研發 - 蝕刻設備)
4. tel (東京威力科創 - 塗佈顯影/蝕刻)
5. kla (科磊 - 製程檢測與計量)
6. nikon (尼康 - 步進式與浸潤式微影)
7. canon (佳能 - 微影與 Nanoimprint)
8. shin_etsu (信越化學 - 矽晶圓與光阻劑)
9. sumco (勝高 - 高純度矽晶圓)
10. globalwafers (環球晶 - 矽晶圓)
11. jsr (JSR - 先進光阻劑)
12. synopsys (新思科技 - EDA 與 IP)
13. cadence (益華電腦 - EDA 工具)
14. arm (安謀 - 矽智財 IP)

資料結構要求：
輸出一組 JSON 陣列，每個物件包含：
- id (string)
- name_zh (string)
- name_en (string)
- country (string)
- roles (array: ["supplier"])
- segment (string: "equipment" | "materials" | "eda_ip")
- active (array: [start_year, end_year])
- as_supplier (object: { category, since, tier, key_products_zh (array), milestones (array) })
- relationship_notes_zh (string)
- confidence (string: "high")

注意：請僅輸出標準 JSON 內容，不要包含 markdown 說明或任何無關文字。
"""

print("正在呼叫 Gemini API 生成 Batch 3 供應商資料...")

response = client.models.generate_content(
    model="gemini-3.8-flash",
    contents=prompt,
)

output_dir = "chipwar/data"
os.makedirs(output_dir, exist_ok=True)
output_file = os.path.join(output_dir, "suppliers.json")

# 清除可能的 Codeblock 標籤
raw_text = response.text.strip()
if raw_text.startswith("```json"):
    raw_text = raw_text[7:]
if raw_text.startswith("```"):
    raw_text = raw_text[3:]
if raw_text.endswith("```"):
    raw_text = raw_text[:-3]
raw_text = raw_text.strip()

with open(output_file, "w", encoding="utf-8") as f:
    f.write(raw_text)

print(f"生成完畢！ Batch 3 供應商 JSON 已成功寫入 {output_file}")
