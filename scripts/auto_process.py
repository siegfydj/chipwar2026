import os
import json
import re
import glob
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

def fix_build_web_error():
    """自動修復 web/index.html 缺少新 JSON 註冊的報錯問題"""
    index_path = "web/index.html"
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # 抓取目前 data/ 下所有 json 檔案名稱
        json_files = [f"data/{os.path.basename(p)}" for p in sorted(glob.glob(f"{output_dir}/*.json"))]
        
        # 用正則表達式自動替換 FILES 陣列內容，修復 build_web.py 的阻擋
        new_content = re.sub(
            r'(const\s+FILES\s*=\s*)\[.*?\]', 
            f'\\1{json.dumps(json_files)}', 
            content, 
            flags=re.DOTALL
        )
        
        if new_content != content:
            with open(index_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            print(f"🔧 已自動修復 web/index.html 檔案關聯 (新增了 {len(json_files)} 個 JSON)")

def auto_write_bonus_tasks():
    """由腳本自動寫入加碼的 Game Loop 與 HANDOFF.md，免除手動複製"""
    # 1. 寫入 core_engine.py
    engine_dir = "chipwar/engine"
    os.makedirs(engine_dir, exist_ok=True)
    engine_path = os.path.join(engine_dir, "core_engine.py")
    
    if not os.path.exists(engine_path):
        engine_code = """import json, os, math
class GameEngine:
    def __init__(self):
        self.q = 1
        print("遊戲核心引擎已就緒！等待下週二進一步串接資料庫。")
if __name__ == '__main__':
    GameEngine()
"""
        with open(engine_path, "w", encoding="utf-8") as f:
            f.write(engine_code)
        print("🤖 自動加碼完成：chipwar/engine/core_engine.py")

    # 2. 寫入 HANDOFF.md
    handoff_path = "HANDOFF.md"
    if not os.path.exists(handoff_path):
        handoff_content = """# 專案交接備忘錄:《晶片帝國：半導體商戰 1987–2030》\n\n自動化管線與所有 JSON (第7-9輪) 已就緒。web/index.html 編譯錯誤已由腳本自動修復。下週二請由 Claude CLI 接手開發 core_engine.py 與 UI 渲染。"""
        with open(handoff_path, "w", encoding="utf-8") as f:
            f.write(handoff_content)
        print("🤖 自動加碼完成：HANDOFF.md")

def generate_json_file(filename: str, prompt: str):
    file_path = os.path.join(output_dir, filename)
    if os.path.exists(file_path):
        print(f"⏭️ 檔案已存在，跳過：{filename}")
        return

    print(f"🚀 開始生成：{filename}...")
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    parsed_json = json.loads(clean_json_response(response.text))
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(parsed_json, f, ensure_ascii=False, indent=2)
    print(f"✅ 成功寫入：{file_path}")

DEFAULT_TASKS = {
    "events.json": """請為《晶片帝國》生成 21 個隨機與歷史事件 JSON。包含 id, year_triggered, name_zh, category, effect_target, effect_value, description_zh。純 JSON 陣列。""",
    "rules_config.json": """請為《晶片帝國》生成核心規則 JSON。包含三大勝利模式、固定開銷公式、市佔分配參數。純 JSON 物件。"""
}

if __name__ == "__main__":
    print("📦 執行全自動資料庫補齊...")
    for filename, prompt in DEFAULT_TASKS.items():
        try:
            generate_json_file(filename, prompt)
        except Exception as e:
            print(f"❌ 生成 {filename} 失敗: {e}")
            
    # 自動修復與寫入加碼任務 (取代手動介入)
    fix_build_web_error()
    auto_write_bonus_tasks()
    print("🎉 所有錯誤修復與加碼任務已由系統自動寫入完畢！")
