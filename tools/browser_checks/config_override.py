"""Deep-merge a JSON override into chipwar/data/config.json for this process only (nothing on disk changes)."""
import json


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def install(path):
    from chipwar import engine
    over = json.load(open(path, encoding="utf-8"))
    orig = engine.load_json

    def patched(name):
        data = orig(name)
        return _merge(data, over) if name == "config.json" else data
    engine.load_json = patched
