import os
import json
import sys
from pathlib import Path
from typing import Dict, Any, List

# 定義各 JSON 檔案預期的 Schema 規範與型態
SCHEMAS = {
    "suppliers.json": {
        "required_fields": {
            "id": str,
            "name_zh": str,
            "name_en": str,
            "country": str,
            "roles": list,
            "segment": str,
            "active": list,
            "as_supplier": dict,
            "confidence": str
        },
        "nested_checks": {
            "as_supplier": {
                "category": str,
                "since": int,
                "tier": int,
                "key_products_zh": list,
                "milestones": list
            }
        }
    },
    "order_battles.json": {
        "required_fields": {
            "id": str,
            "year": int,
            "customer": str,
            "contenders": list,
            "winner": str,
            "deciding_factors": list,
            "what_happened_zh": str,
            "lessons_zh": str
        }
    },
    "cards.json": {
        "required_fields": {
            "id": str,
            "name_zh": str,
            "type": str,
            "cost": dict,
            "target": str,
            "effect_zh": str,
            "flavor_text_zh": str
        },
        "nested_checks": {
            "cost": {
                "capital": int,
                "engineering_power": int
            }
        }
    },
    "companies.json": {
        "required_fields": {
            "id": str,
            "name_zh": str,
            "name_en": str,
            "country": str,
            "roles": list
        }
    },
    "competitors.json": {
        "required_fields": {
            "id": str,
            "name_zh": str,
            "name_en": str,
            "country": str,
            "roles": list
        }
    }
}

def validate_item(item: Dict[str, Any], schema_spec: Dict[str, Any], path_prefix: str) -> List[str]:
    """檢核單筆 JSON 物件的欄位與形態"""
    errors = []
    req_fields = schema_spec.get("required_fields", {})
    
    # 一級欄位檢核
    for field, expected_type in req_fields.items():
        if field not in item:
            errors.append(f"{path_prefix} 缺少必要欄位: '{field}'")
        elif not isinstance(item[field], expected_type):
            errors.append(
                f"{path_prefix} 欄位 '{field}' 型態錯誤: 預期 {expected_type.__name__}，實際為 {type(item[field]).__name__}"
            )

    # 巢狀物件欄位檢核 (如 as_supplier, cost)
    nested_checks = schema_spec.get("nested_checks", {})
    for parent_field, sub_spec in nested_checks.items():
        if parent_field in item and isinstance(item[parent_field], dict):
            for sub_field, expected_type in sub_spec.items():
                if sub_field not in item[parent_field]:
                    errors.append(f"{path_prefix} > {parent_field} 缺少欄位: '{sub_field}'")
                elif not isinstance(item[parent_field][sub_field], expected_type):
                    actual_t = type(item[parent_field][sub_field]).__name__
                    errors.append(
                        f"{path_prefix} > {parent_field}.{sub_field} 型態錯誤: 預期 {expected_type.__name__}，實際為 {actual_t}"
                    )
                    
    return errors

def validate_data_directory(data_dir: str = "chipwar/data") -> bool:
    target_path = Path(data_dir)
    if not target_path.exists():
        print(f"❌ 找不到資料目錄: {data_dir}")
        return False

    json_files = list(target_path.glob("*.json"))
    if not json_files:
        print(f"⚠️ {data_dir} 下沒有發現 JSON 檔案")
        return True

    total_errors = []
    checked_count = 0

    print(f"🔍 開始檢核 {data_dir} 目錄下的 JSON 檔案 Schema...\n" + "=" * 60)

    for file_path in json_files:
        filename = file_path.name
        checked_count += 1
        print(f"\n📄 檢查檔案: {filename}")
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            total_errors.append(f"❌ [{filename}] 語法錯誤 (JSONDecodeError): {e}")
            continue
        except Exception as e:
            total_errors.append(f"❌ [{filename}] 讀取失敗: {e}")
            continue

        if not isinstance(data, list):
            print(f"  ℹ️ 最上層結構非 Array/List，僅驗證 JSON 語法完整性。")
            continue

        schema_spec = SCHEMAS.get(filename)
        file_errors = []

        if schema_spec:
            for idx, item in enumerate(data):
                item_id = item.get("id", f"Index_{idx}")
                prefix = f"[{filename} -> {item_id}]"
                item_errs = validate_item(item, schema_spec, prefix)
                file_errors.extend(item_errs)
        else:
            print(f"  ℹ️ 未定義專用 Schema，僅完成通用 JSON 讀取驗證。")

        if file_errors:
            for err in file_errors:
                print(f"  ❌ {err}")
            total_errors.extend(file_errors)
        else:
            print(f"  ✅ 驗證通過 ({len(data)} 筆紀錄符合規範)")

    print("\n" + "=" * 60)
    if total_errors:
        print(f"❌ 檢核失敗: 共發現 {len(total_errors)} 個錯誤或缺少欄位！")
        return False
    else:
        print(f"🎉 檢核成功: 全部 {checked_count} 個 JSON 檔案均通過 Schema 驗證！")
        return True

if __name__ == "__main__":
    success = validate_data_directory()
    if not success:
        sys.exit(1)  # 傳回非零 Exit Code，讓 GitHub Actions 自動認定為失敗
