"""Event text localisation. Translations live in data/events_<lang>.json:

    {"<event id>": {"title": "...", "text": "...", "choices": [{"label": "...", "result": "..."}]}}

Chinese (zh) is the source language inside events.json. Missing ids fall back to Chinese.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Dict, List

DATA_DIR = Path(__file__).parent / "data"
SOURCE_LANG = "zh"


def load(lang: str) -> Dict[str, dict]:
    if lang == SOURCE_LANG:
        return {}
    path = DATA_DIR / f"events_{lang}.json"
    if not path.exists():
        raise ValueError(f"no translation file for language '{lang}'")
    return json.loads(path.read_text(encoding="utf-8"))


def localize(events: List[dict], tr: Dict[str, dict]) -> List[dict]:
    out = []
    for e in events:
        t = tr.get(e["id"])
        if t:
            e = copy.deepcopy(e)
            for k in ("title", "text"):
                if t.get(k):
                    e[k] = t[k]
            tch = t.get("choices", [])
            if len(tch) == len(e.get("choices", [])):
                for ch, c in zip(e["choices"], tch):
                    ch.update({k: v for k, v in c.items() if k in ("label", "result") and v})
        out.append(e)
    return out
