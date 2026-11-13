import copy
import json
from pathlib import Path

from chipwar.lint import lint_directory

DATA = Path(__file__).resolve().parents[1] / "chipwar" / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_shipped_directory_passes_lint():
    directory = load("directory.json")
    nodes = [item["name"] for item in load("tech_nodes.json")]
    assert len(directory) == 28
    assert lint_directory(directory, nodes, load("competitors.json")) == []


def test_directory_lint_rejects_duplicate_ids_unknown_nodes_bad_years_and_role_mismatch():
    directory = copy.deepcopy(load("directory.json"))
    directory[1]["id"] = directory[0]["id"]
    directory[0]["as_customer"]["best_node"] = "999nm"
    directory[0]["active"] = [2030, 2020]
    directory[0]["roles"] = ["rival"]

    nodes = [item["name"] for item in load("tech_nodes.json")]
    errors = lint_directory(directory, nodes, load("competitors.json"))
    joined = "\\n".join(errors)
    assert "duplicate id" in joined
    assert "unknown node '999nm'" in joined
    assert "active must be" in joined
    assert "roles must match" in joined


def test_directory_rival_history_must_match_game_rival_timeline():
    directory = copy.deepcopy(load("directory.json"))
    umc = next(item for item in directory if item["id"] == "umc")
    umc["as_rival"]["best_node_history"][0] = [1985, "0.8um"]

    nodes = [item["name"] for item in load("tech_nodes.json")]
    errors = lint_directory(directory, nodes, load("competitors.json"))
    assert any("does not match competitors.json timeline" in error for error in errors)
