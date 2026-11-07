import os
import json
import re
from google import genai

# 1. 驗證環境變數中的 GEMINI_API_KEY
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("未設定 GEMINI_API_KEY 環境變數，請檢查 GitHub Repository Secrets 設定。")

client = genai.Client(api_key=api_key)

# 2. 確定資料輸出目錄
output_dir = "chipwar/data"
os.makedirs(output_dir, exist_ok=True)

def clean_json_response(raw_text: str) -> str:
    """清理 API 回傳可能包含的 Markdown Codeblock 標記"""
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()

def run_task(task_name: str, prompt: str, filename: str):
    """通用 Gemini 請求與存檔處理函式"""
    print(f"\n==========================================")
    print(f"🚀 開始執行任務：{task_name}")
    print(f"==========================================")
    
    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt
        )
        
        json_content = clean_json_response(response.text)
        
        # 簡單驗證 JSON 語法
        parsed = json.loads(json_content)
        
        file_path = os.path.join(output_dir, filename)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(parsed, f, ensure_ascii=False, indent=2)
            
        print(f"✅ 【{task_name}】執行完成！共生成 {len(parsed)} 筆資料，已寫入 {file_path}")
        
    except json.JSONDecodeError as e:
        print(f"❌ 【{task_name}】解析 JSON 失敗：{e}")
        # 若語法極度特殊，寫入原始內容作為 Log 除錯
        file_path = os.path.join(output_dir, f"{filename}.raw.log")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(response.text)
        raise e
    except Exception as e:
        print(f"❌ 【{task_name}】發生錯誤：{e}")
        raise e

# ==============================================================================
# 任務 1：第 7 輪 Batch 3 (設備與材料供應商 - 14 家)
# ==============================================================================
prompt_suppliers = """
請為半導體模擬經營遊戲《晶片帝國：半導體商戰 1987–2030》（chipwar2026）生成第 7 輪公司目錄 Batch 3：設備與材料供應商 (Suppliers)。

必須包含以下 14 家關鍵半導體供應商：
1. asml (艾司摩爾) 2. amat (應用材料) 3. lam_research (科林研發) 4. tel (東京威力科創) 
5. kla (科磊) 6. nikon (尼康) 7. canon (佳能) 8. shin_etsu (信越化學) 
9. sumco (勝高) 10. globalwafers (環球晶) 11. jsr (JSR) 12. synopsys (新思科技) 
13. cadence (益華電腦) 14. arm (安謀)

輸出的 JSON 格式為陣列，物件包含欄位：
- id (string)
- name_zh (string)
- name_en (string)
- country (string)
- roles (array: ["supplier"])
- segment (string: "equipment" | "materials" | "eda_ip")
- active (array of int: [start_year, end_year])
- as_supplier (object: { category: string, since: int, tier: int, key_products_zh: array, milestones: array })
- relationship_notes_zh (string)
- confidence (string: "high")

請直接輸出純粹且符合語法的 JSON 陣列，不要加入 Markdown 註記或額外說明文字。
"""

# ==============================================================================
# 任務 2：第 8 輪 Part A (歷史訂單戰案例 - 15 筆)
# ==============================================================================
prompt_order_battles = """
請為《晶片帝國：半導體商戰 1987–2030》生成第 8 輪 Part A：15 個真實半導體歷史訂單爭奪案例 (Order Battles)。

涵蓋 1987-2030 年間真實的代工與晶片訂單大戰，例如：
- 蘋果 A9 雙代工戰 (台積電 vs 三星)
- NVIDIA Pascal / Volta 世代獨家下單台積電
- 高通 Snapdragon 8 Gen 1 與 8+ Gen 1 轉單事件
- 聯發科 5G 旗艦晶片下單策略
- IBM PC 8088 採購歷史決策等

輸出的 JSON 格式為陣列，物件包含欄位：
- id (string, 例如: "battle_apple_a9_2015")
- year (int)
- customer (string, 客戶名稱)
- contenders (array of string, 參與競標的代工廠/業者)
- winner (string, 最終勝出者)
- deciding_factors (array of string: "price" | "tech" | "yield" | "capacity" | "trust" | "ecosystem")
- what_happened_zh (string, 歷史過程描述，120 字以內)
- lessons_zh (string, 遊戲機制啟示，60 字以內)

請直接輸出純粹且符合語法的 JSON 陣列，不要加入 Markdown 註記或額外說明文字。
"""

# ==============================================================================
# 任務 3：第 8 輪 Part C (策略與戰術卡牌 - 40 張)
# ==============================================================================
prompt_cards = """
請為《晶片帝國：半導體商戰 1987–2030》生成第 8 輪 Part C：40 張策略與戰術卡牌 (Cards)。

包含：
- 30 張玩家策略卡 (Player Cards: 研發突破、擴產產能、客戶挖角、良率攻堅、專利防禦等)
- 10 張對手卡/環境影響卡 (Competitor/Event Cards: 價格戰、專利訴訟、人才挖角、供應鏈中斷等)
- 嚴格合規：不可包含任何非法回扣、漂綠或違規審查題材。

輸出的 JSON 格式為陣列，物件包含欄位：
- id (string, 例如: "card_yield_sprint")
- name_zh (string, 卡牌名稱)
- type (string: "player_tech" | "player_biz" | "player_ops" | "competitor_attack" | "market_shock")
- cost (object: { capital: int, engineering_power: int })
- target (string: "self" | "competitor" | "market")
- effect_zh (string, 具體卡牌效果描述)
- flavor_text_zh (string, 歷史背景或趣味描述)

請直接輸出純粹且符合語法的 JSON 陣列，不要加入 Markdown 註記或額外說明文字。
"""

# ==============================================================================
# 主執行區塊
# ==============================================================================
if __name__ == "__main__":
    print("🌟 啟動 ChipWar2026 全自動多任務生成作業...")
    
    # 執行任務 1：供應商資料
    run_task("第 7 輪 設備與材料供應商", prompt_suppliers, "suppliers.json")
    
    # 執行任務 2：歷史訂單戰案例
    run_task("第 8 輪 歷史訂單戰案例", prompt_order_battles, "order_battles.json")
    
    # 執行任務 3：策略與戰術卡牌
    run_task("第 8 輪 策略與戰術卡牌", prompt_cards, "cards.json")
    
    print("\n🎉 所有雲端自動化任務已成功完成並寫入 chipwar/data/！")
