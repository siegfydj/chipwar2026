"""Importer regression tests use generated miniature WebP fixtures; no copyrighted assets bundled."""
import json
import hashlib
import zipfile
from pathlib import Path

import pytest
from tools import import_approved_chibi as importer


def _setup(tmp_path, monkeypatch, n=23):
    rows = []
    for i in range(n):
        cid = f"exec_{i+55:03d}"
        rows.append({"character_id":cid,"identity_art_approved":True,
                     "review_package":"approved_review.zip",
                     "portrait_asset":None,
                     "portrait_status":"owner_approved_asset_not_uploaded"})
    art = tmp_path / "web" / "art"
    art.mkdir(parents=True)
    manifest = art / "chibi_character_manifest.json"
    manifest.write_text(json.dumps({"characters":rows}), encoding="utf-8")
    monkeypatch.setattr(importer,"MANIFEST",manifest)
    monkeypatch.setattr(importer,"ASSET_ROOT",art / "portraits")
    lock = art / "APPROVED_PORTRAIT_SHA256.txt"
    raw = b"RIFF" + b"\x08\x00\x00\x00" + b"WEBP" + b"VP8Xdummy-image"
    digest = hashlib.sha256(raw).hexdigest()
    lock.write_text("".join(row["character_id"] + " " + digest + "\n" for row in rows), encoding="utf-8")
    monkeypatch.setattr(importer,"SHA_LOCK",lock)
    return rows,manifest


def _zip(tmp_path, ids):
    path = tmp_path / "approved_review.zip"
    with zipfile.ZipFile(path,"w") as z:
        for cid in ids:
            z.writestr("someprefix/assets/" + cid + ".webp", b"RIFF" + b"\x08\x00\x00\x00" + b"WEBP" + b"VP8Xdummy-image")
    return path


def test_importer_dry_run_and_full_import(tmp_path,monkeypatch):
    rows,manifest = _setup(tmp_path,monkeypatch)
    source = _zip(tmp_path,[x["character_id"] for x in rows])
    before = manifest.read_bytes()
    result = importer.import_art([source],dry_run=True)
    assert result["images"] == 23 and manifest.read_bytes() == before
    assert not importer.ASSET_ROOT.exists()
    done = importer.import_art([source])
    assert done["images"] == 23
    stored = json.loads(manifest.read_text(encoding="utf-8"))["characters"]
    assert all(row["portrait_status"] == "owner_approved_asset_committed" for row in stored)
    assert all((tmp_path / "web" / row["portrait_asset"]).is_file() for row in stored)
    assert all(len(row["portrait_sha256"]) == 64 for row in stored)


def test_importer_refuses_missing_identity_and_wrong_archive(tmp_path,monkeypatch):
    rows,manifest = _setup(tmp_path,monkeypatch)
    with pytest.raises(ValueError,match="Missing approved images"):
        importer.import_art([_zip(tmp_path,["exec_055"])])
    assert not importer.ASSET_ROOT.exists()
    rows[0]["review_package"] = "some_other_review.zip"
    manifest.write_text(json.dumps({"characters":rows}),encoding="utf-8")
    with pytest.raises(ValueError,match="expected archive"):
        importer.import_art([_zip(tmp_path,[x["character_id"] for x in rows])])


def test_importer_rejects_modified_approved_digest(tmp_path, monkeypatch):
    rows, _ = _setup(tmp_path, monkeypatch)
    archive = _zip(tmp_path,[r["character_id"] for r in rows])
    importer.SHA_LOCK.write_text("".join(r["character_id"] + " " + "0"*64 + "\n" for r in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="differs from owner-approved"):
        importer.import_art([archive])


def test_importer_rejects_invalid_webp(tmp_path):
    f=tmp_path/"invalid.zip"
    with zipfile.ZipFile(f,"w") as z:
        z.writestr("assets/exec_055.webp",b"not really a webp file")
    with pytest.raises(ValueError,match="invalid WebP"):
        importer.read_webps(f)

def test_build_keeps_gallery_as_external_asset(tmp_path):
    import subprocess
    import sys
    output = tmp_path / "chipwar.html"
    subprocess.run([sys.executable, str(ROOT := Path(__file__).resolve().parents[1] / "tools" / "build_web.py"),
                    "--out", str(output)], check=True)
    art_dir = output.parent / "art"
    assert (art_dir / "preview.html").exists()
    assert (art_dir / "chibi_character_manifest.json").exists()
    assert "art/preview.html" in output.read_text(encoding="utf-8")


def test_single_bundle_import_checks_approval_and_provenance(tmp_path, monkeypatch):
    rows, manifest = _setup(tmp_path, monkeypatch)
    raw = b"RIFF" + b"\x08\x00\x00\x00" + b"WEBP" + b"VP8Xdummy-image"
    digest = hashlib.sha256(raw).hexdigest()
    provenance = {
        row["character_id"] + ".webp": {
            "source_archive": "approved_review.zip",
            "sha256": digest,
            "bytes": len(raw)
        } for row in rows
    }
    bundle = tmp_path / "approved_bundle.zip"
    with zipfile.ZipFile(bundle, "w") as out:
        out.writestr("ASSET_PROVENANCE.json", json.dumps({"files": provenance}))
        for filename in provenance:
            out.writestr("web/art/portraits/" + filename, raw)
    assert importer.import_bundle(bundle, dry_run=True)["images"] == 23
    assert not importer.ASSET_ROOT.exists()
    assert importer.import_bundle(bundle)["images"] == 23
    assert sum(1 for _ in importer.ASSET_ROOT.glob("exec_*.webp")) == 23


def test_importer_staging_write_failure_preserves_existing_files(tmp_path, monkeypatch):
    rows, manifest = _setup(tmp_path, monkeypatch)
    archive = _zip(tmp_path, [r["character_id"] for r in rows])
    importer.ASSET_ROOT.mkdir()
    previous = importer.ASSET_ROOT / "exec_055.webp"
    previous.write_bytes(b"prior approved image")
    old_manifest = manifest.read_bytes()
    old_image = previous.read_bytes()
    original_write = Path.write_bytes
    writes = {"count": 0}

    def injected_failure(self, data):
        if self.parent.name == "portraits_new":
            writes["count"] += 1
            if writes["count"] == 6:
                raise OSError("simulated staging disk write error")
        return original_write(self, data)

    monkeypatch.setattr(Path, "write_bytes", injected_failure)
    with pytest.raises(OSError, match="simulated staging"):
        importer.import_art([archive])
    assert manifest.read_bytes() == old_manifest
    assert previous.read_bytes() == old_image
    assert list(importer.ASSET_ROOT.iterdir()) == [previous]


def test_bundle_rejects_large_member_before_decompression(tmp_path, monkeypatch):
    rows, _ = _setup(tmp_path, monkeypatch)
    raw = b"RIFF" + b"\x08\x00\x00\x00" + b"WEBP" + b"VP8Xdummy-image"
    digest = hashlib.sha256(raw).hexdigest()
    entries = {r["character_id"] + ".webp": {
        "source_archive": "approved_review.zip", "sha256": digest, "bytes": len(raw)
    } for r in rows}
    path = tmp_path / "large.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("ASSET_PROVENANCE.json", json.dumps({"files": entries}))
        for name in entries:
            z.writestr("web/art/portraits/" + name, raw)
    monkeypatch.setattr(importer, "MAX_WEBP_BYTES", 20)
    with pytest.raises(ValueError, match="too large"):
        importer.import_bundle(path)
