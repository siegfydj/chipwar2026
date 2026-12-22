"""Static lint for the T20 action-error dictionary and raise sites."""
from __future__ import annotations

import ast
import json
from pathlib import Path
from string import Formatter

REQUIRED = ("zh", "en", "hint_zh", "hint_en", "label_zh", "label_en")
SOURCES = ("engine.py", "finance.py", "negotiation.py", "webapi.py", "cli.py", "executives.py", "fx_engine.py",
           "order_battle.py", "loan_quiz.py", "rd_team.py", "rd_materials.py", "rd_resources.py")
PLACEHOLDERS = set(Formatter().parse("x"))


def lint_action_errors(data_dir: Path) -> list[str]:
    errors = []
    path = data_dir / "action_errors.json"
    if not path.is_file():
        return ["missing action_errors.json"]
    try:
        dictionary = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        return [f"invalid action_errors.json: {e}"]
    if not isinstance(dictionary, dict):
        return ["action_errors.json must be an object"]
    for code, entry in dictionary.items():
        if not isinstance(entry, dict):
            errors.append(f"{code}: entry must be an object")
            continue
        for field in REQUIRED:
            if not isinstance(entry.get(field), str) or not entry.get(field).strip():
                errors.append(f"{code}: missing {field}")
        for field in ("zh", "en", "hint_zh", "hint_en", "label_zh", "label_en"):
            if not isinstance(entry.get(field), str):
                continue
            try:
                parts = list(Formatter().parse(entry[field]))
                for _, name, format_spec, conversion in parts:
                    if name and not name.isidentifier():
                        errors.append(f"{code}.{field}: invalid placeholder {name!r}")
            except ValueError as e:
                errors.append(f"{code}.{field}: malformed placeholder ({e})")
        if all(isinstance(entry.get(k), str) for k in ("zh", "en")):
            zh = {name for _, name, _, _ in Formatter().parse(entry["zh"]) if name}
            en = {name for _, name, _, _ in Formatter().parse(entry["en"]) if name}
            if zh != en:
                errors.append(f"{code}: zh/en placeholders differ: {zh} vs {en}")

    for filename in SOURCES:
        source = data_dir.parent / filename
        try:
            tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
        except (OSError, SyntaxError) as e:
            errors.append(f"{filename}: unable to parse: {e}")
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Raise) or not isinstance(node.exc, ast.Call):
                continue
            call = node.exc
            if not isinstance(call.func, ast.Name) or call.func.id != "ActionError":
                continue
            if not call.args or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                errors.append(f"{filename}:{node.lineno}: ActionError requires a literal code")
                continue
            code = call.args[0].value
            if code not in dictionary:
                errors.append(f"{filename}:{node.lineno}: unknown action code {code!r}")
    errors.extend(_unreferenced_codes(data_dir, dictionary))
    return errors


def _unreferenced_codes(data_dir: Path, dictionary: dict) -> list[str]:
    """Every catalog code must appear as a string literal somewhere in the action code."""
    literals = set()
    for filename in SOURCES + ("action_checks.py",):
        try:
            tree = ast.parse((data_dir.parent / filename).read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue
        literals.update(n.value for n in ast.walk(tree)
                        if isinstance(n, ast.Constant) and isinstance(n.value, str))
    return [f"{code}: catalog code is never referenced (dead code or missing wiring)"
            for code in dictionary if code not in literals]
