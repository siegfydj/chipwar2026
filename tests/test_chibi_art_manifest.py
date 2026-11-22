"""Read-only contract checks for the approved unified chibi art identity manifest."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "web" / "art" / "chibi_character_manifest.json"
ROSTER = ROOT / "chipwar" / "data" / "executives.json"
APPROVED_IDS = {"exec_055", "exec_056", "exec_057", "exec_058", "exec_059", "exec_060", "exec_061", "exec_062", "exec_063", "exec_064", "exec_065", "exec_067", "exec_068", "exec_069", "exec_070", "exec_071", "exec_072", "exec_073", "exec_074", "exec_075", "exec_076", "exec_077", "exec_078"}

def test_historical_chibi_manifest_ids_and_flags():
    manifest = json.loads(ART.read_text(encoding="utf-8"))
    executives = json.loads(ROSTER.read_text(encoding="utf-8"))["executives"]
    historic = {row["id"]: row for row in executives if row.get("historical")}
    characters = {row["character_id"]: row for row in manifest["characters"]}

    assert len(characters) == len(manifest["characters"]) == len(historic) == 23
    assert set(characters) == set(historic)
    assert manifest["owner_approved_style"] is True
    assert manifest["owner_approved_identity_portraits"] is True  # 23/23 portraits approved

    for cid, mapped in characters.items():
        record = historic[cid]
        assert mapped["name_zh"] == record["name_zh"]
        assert mapped["name_en"] == record["name_en"]
        assert mapped["company_id"] == record["home"]
        assert [mapped["history_start_year"], mapped["history_end_year"]] == record["available"]
        assert mapped["founder_no_poach"] is bool(record.get("no_poach"))
        assert mapped["history_verified"] is bool(record["historical"]["verified"])
        assert mapped.get("identity_art_approved", False) is (cid in APPROVED_IDS)
        assert mapped["portrait_approval_date"] == "2026-11-22"
        source = ("chipwar_historical_chibi_batch6_review.zip" if cid in {"exec_067", "exec_068", "exec_071"} else "chipwar_historical_chibi_batch5_review.zip" if cid in {"exec_074", "exec_075", "exec_076", "exec_078"} else "chipwar_historical_chibi_batch4_review.zip" if cid in {"exec_069", "exec_070", "exec_072", "exec_073"} else "chipwar_historical_chibi_batch3_review.zip" if cid in {"exec_061", "exec_063", "exec_064", "exec_065"} else "chipwar_historical_chibi_batch2_review.zip" if cid in {"exec_056", "exec_058", "exec_059", "exec_060"} else "chipwar_historical_chibi_four_review_v1.zip")
        assert mapped["review_package"] == source
        if mapped["portrait_asset"] is None:
            assert mapped["portrait_status"] == "owner_approved_asset_not_uploaded"
        else:
            from hashlib import sha256
            image = ROOT / "web" / mapped["portrait_asset"]
            assert image.is_file()
            raw = image.read_bytes()
            assert raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
            assert sha256(raw).hexdigest() == mapped["portrait_sha256"]
            assert mapped["portrait_status"] == "owner_approved_asset_committed"
            assert mapped["portrait_source_archive"] == source

    assert {cid for cid, row in characters.items() if row["founder_no_poach"]} == {
        "exec_055", "exec_057", "exec_062"
    }
    assert all(row["history_verified"] for row in characters.values())
    assert characters["exec_071"]["history_end_year_verified"] is False
    assert characters["exec_071"]["last_documented_year"] == 2004

def test_prototypes_are_not_assigned_to_historical_people():
    manifest = json.loads(ART.read_text(encoding="utf-8"))
    prototypes = manifest["prototypes"]
    assert prototypes["in_github"] is False
    assert prototypes["identity_mapped"] is False
    assert prototypes["count"] == len(prototypes["ids"]) == 6
    assert len(set(prototypes["ids"])) == 6
    assert all(x.startswith("prototype_") for x in prototypes["ids"])


def test_terry_gou_independent_approved_art_is_unmapped():
    manifest = json.loads(ART.read_text(encoding="utf-8"))
    entries = manifest["extra_approved_unmapped_portraits"]
    assert len(entries) == 1
    terry = entries[0]
    assert terry["name_en"] == "Terry Gou"
    assert terry["name_zh"] == "郭台銘"
    assert terry["character_id"] is None
    assert terry["identity_art_approved"] is True
    assert terry["portrait_status"] == "owner_approved_unmapped_asset_not_uploaded"
    assert terry["review_package"] == "chipwar_terry_gou_chibi_review_v1.zip"
    assert terry["name_en"] not in [x["name_en"] for x in manifest["characters"]]


def test_manifest_preview_page_is_read_only_and_reports_missing_assets():
    page = (ROOT / "web" / "art" / "preview.html").read_text(encoding="utf-8")
    assert 'chibi_character_manifest.json' in page
    assert 'portrait_asset' in page
    assert 'identity_art_approved' in page
    assert '圖片未入庫' in page
    assert '圖片載入失敗' in page
    assert 'fetch(' in page
    assert 'replaceChildren()' in page
    assert 'play_card(' not in page
    assert 'new_game(' not in page
