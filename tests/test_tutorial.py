import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_t6_tutorial_script_file_schema():
    script_path = ROOT / "docs" / "handoff" / "incoming" / "gemini_t6_tutorial_script.json"
    assert script_path.exists(), "Tutorial script file missing"
    data = json.loads(script_path.read_text(encoding="utf-8"))
    assert len(data) == 10, "Tutorial must have exactly 10 steps"
    expected_targets = {"header", "offers", "rnd", "fabs", "finance", "event", "next", "report", "rivals"}

    for idx, item in enumerate(data, start=1):
        assert item["step"] == idx
        assert item["target"] in expected_targets
        assert item["title_zh"].strip() and item["text_zh"].strip()
        assert item["title_en"].strip() and item["text_en"].strip()

    # Step 9 after T4 P2 specification
    step9 = data[8]
    assert step9["step"] == 9
    assert "text_zh_after_t4" in step9 and "產能分配會議" in step9["text_zh_after_t4"]
    assert "text_en_after_t4" in step9 and "capacity meeting" in step9["text_en_after_t4"].lower()


def test_web_index_html_integrates_tutorial():
    html_path = ROOT / "web" / "index.html"
    assert html_path.exists()
    content = html_path.read_text(encoding="utf-8")

    # DOM elements
    assert 'id="btn-tutorial"' in content
    assert 'id="tutorial-overlay"' in content
    assert 'id="tutorial-spotlight"' in content
    assert 'id="tutorial-card"' in content
    assert 'id="btn-tutorial-next"' in content
    assert 'id="btn-tutorial-prev"' in content
    assert 'id="btn-tutorial-skip"' in content

    # Localization in static table
    assert '"btn-tutorial": ["教學", "Tutorial"]' in content

    # Step 9 after T4 text verified in web implementation
    assert "每年第四季將召開產能分配會議" in content
    assert "The Q4 capacity meeting is the crucial battle" in content

    # Step 7 button name alignment
    assert "下一季" in content
    assert "Next Quarter" in content

    # LocalStorage guard with try-catch
    assert 'localStorage.getItem(TUTORIAL_KEY)' in content
    assert 'localStorage.setItem(TUTORIAL_KEY' in content
    assert 'chipwar.tutorial.seen' in content

    # Target selectors present in HTML
    targets = ["offers", "rd", "fabs", "finance", "btn-next", "report", "rivals", "kpis", "bar", "event-recovery"]
    for t in targets:
        assert t in content
