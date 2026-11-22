"""Import owner-approved WebP portraits from six review ZIPs into the repository.

Run: python tools/import_approved_chibi.py --archives /path/to/*_review.zip

This imports artwork only; it never changes gameplay, character IDs,
or historical verification. All 23 IDs must be owner approved.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "web" / "art" / "chibi_character_manifest.json"
ASSET_ROOT = ROOT / "web" / "art" / "portraits"
SHA_LOCK = ROOT / "web" / "art" / "APPROVED_PORTRAIT_SHA256.txt"
NAME_RE = re.compile(r"^exec_\d{3}\.webp$")


def read_webps(archive: Path) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            name = Path(info.filename).name
            if not NAME_RE.fullmatch(name):
                continue
            if name in files:
                raise ValueError(f"{archive}: duplicate entry {name}")
            data = z.read(info)
            if not (len(data) > 16 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
                raise ValueError(f"{archive}: invalid WebP {name}")
            files[name] = data
    if not files:
        raise ValueError(f"{archive}: no executive WebPs")
    return files


def load_approval_hashes() -> dict[str, str]:
    """Read exact bytes approved by the owner; fail closed if the lock is missing."""
    locked: dict[str, str] = {}
    for raw in SHA_LOCK.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2 or not re.fullmatch(r"exec_\d{3}", parts[0]) or not re.fullmatch(r"[0-9a-f]{64}", parts[1]):
            raise ValueError(f"Invalid approved digest entry: {line!r}")
        cid, digest = parts
        if cid in locked:
            raise ValueError(f"Duplicate approved digest: {cid}")
        locked[cid] = digest
    if len(locked) != 23:
        raise ValueError(f"Expected 23 approved hashes, got {len(locked)}")
    return locked


def import_art(archives: list[Path], dry_run: bool = False) -> dict:
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    characters = {row["character_id"]: row for row in m["characters"]}
    if len(characters) != 23 or not all(row.get("identity_art_approved") for row in characters.values()):
        raise ValueError("Expected 23 individually approved historical executives")
    locked = load_approval_hashes()
    if set(locked) != set(characters):
        raise ValueError("Digest lock and character roster IDs differ")
    content: dict[str, bytes] = {}
    sources: dict[str, str] = {}
    for archive in archives:
        if not archive.is_file():
            raise FileNotFoundError(archive)
        for filename, data in read_webps(archive).items():
            cid = filename.removesuffix(".webp")
            if cid not in characters:
                raise ValueError(f"Unknown character: {cid}")
            expected = characters[cid].get("review_package")
            if expected != archive.name:
                raise ValueError(f"{cid}: expected archive {expected}, got {archive.name}")
            if cid in content:
                raise ValueError(f"Duplicate character across archives: {cid}")
            actual = hashlib.sha256(data).hexdigest()
            if actual != locked[cid]:
                raise ValueError(f"{cid}: image differs from owner-approved SHA256")
            content[cid], sources[cid] = data, archive.name
    missing = sorted(set(characters) - set(content))
    if missing or len(content) != 23:
        raise ValueError(f"Missing approved images: {missing}")
    for cid, data in sorted(content.items()):
        path = ASSET_ROOT / f"{cid}.webp"
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        row = characters[cid]
        row["portrait_asset"] = f"art/portraits/{cid}.webp"
        row["portrait_status"] = "owner_approved_asset_committed"
        row["portrait_sha256"] = hashlib.sha256(data).hexdigest()
        row["portrait_source_archive"] = sources[cid]
    if not dry_run:
        MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"images": len(content), "dry_run": dry_run,
            "sha256": {cid: hashlib.sha256(data).hexdigest() for cid, data in sorted(content.items())}}


def import_bundle(bundle: Path, dry_run: bool = False) -> dict:
    """Import a single vetted deliverable ZIP, preserving original review-package provenance."""
    with zipfile.ZipFile(bundle) as z:
        index = json.loads(z.read("ASSET_PROVENANCE.json").decode("utf-8"))["files"]
        expected_ids = set(load_approval_hashes())
        found = {n.removesuffix(".webp") for n in index}
        if len(index) != 23 or found != expected_ids:
            raise ValueError(f"Bundle must have exactly 23 known IDs: {sorted(expected_ids - found)}")
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            groups: dict[str, list[tuple[str, bytes]]] = {}
            for name, entry in sorted(index.items()):
                if not NAME_RE.fullmatch(name):
                    raise ValueError(f"Unexpected bundle filename {name}")
                archive_name = entry["source_archive"]
                if Path(archive_name).name != archive_name or not archive_name.endswith(".zip"):
                    raise ValueError(f"Unsafe source archive: {archive_name}")
                data = z.read(f"web/art/portraits/{name}")
                digest = hashlib.sha256(data).hexdigest()
                if digest != entry["sha256"] or digest != load_approval_hashes()[name[:-5]]:
                    raise ValueError(f"Bundle differs from approved bytes: {name}")
                if len(data) != entry["bytes"]:
                    raise ValueError(f"Bundle size mismatch: {name}")
                groups.setdefault(archive_name, []).append((name, data))
            paths = []
            for archive_name, files in sorted(groups.items()):
                dest = directory / archive_name
                with zipfile.ZipFile(dest, "w") as out:
                    for name, data in files:
                        out.writestr("assets/" + name, data)
                paths.append(dest)
            return import_art(paths, dry_run=dry_run)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--archives", nargs="+", type=Path)
    group.add_argument("--bundle", type=Path, help="single approved 23-WebP package ZIP")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()
    result = import_bundle(args.bundle, dry_run=args.dry_run) if args.bundle else import_art(args.archives, dry_run=args.dry_run)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
