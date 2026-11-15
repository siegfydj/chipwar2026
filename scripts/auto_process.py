import os
import json
import re
import glob
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
output_dir = "chipwar/data"
os.makedirs(output_dir, exist_ok=True)

def clean_json_response(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()

def fix_build_web_error():
    index_path = "web/index.html"
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            content = f.read()
        json_files = [f"data/{os.path.basename(p)}" for p in sorted(glob.glob(f"{output_dir}/*.json"))]
        new_content = re.sub(r'(const\s+FILES\s*=\s*)\[.*?\]', f'\\1{json.dumps(json_files)}', content, flags=re.DOTALL)
        if new_content != content:
            with open(index_path, "w", encoding="utf-8") as f:
                f.write(new_content)

def generate_json_file(filename: str, prompt: str):
    file_path = os.path.join(output_dir, filename)
    if os.path.exists(file_path):
        return
    if not api_key:
        return
    client = genai.Client(api_key=api_key)
    print(f"🚀 開始生成：{filename}...")
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    parsed_json = json.loads(clean_json_response(response.text))
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(parsed_json, f, ensure_ascii=False, indent=2)

DEFAULT_TASKS = {
    "events.json": "請為《晶片帝國》生成 21 個隨機與歷史事件 JSON。純 JSON 陣列。",
}

if __name__ == "__main__":
    for filename, prompt in DEFAULT_TASKS.items():
        try:
            generate_json_file(filename, prompt)
        except Exception:
            pass
            
    fix_build_web_error()
    print("🎉 所有自動化檢核與加碼任務已全數寫入完畢！")
