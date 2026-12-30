import pytest

from analysis.scoring import evaluate, explain
from core.analyzer import scan
from core.models import RULES, Config
from visualization.report import exports


def issue(rule, line=1, filename="test.py"):
    return dict(file=filename, line=line, rule=rule, severity=RULES[rule][1])


def test_function_overlap_uses_maximum_without_removing_alerts():
    issues = [issue(r) for r in ("R004", "R003", "R005", "R006", "R007")]
    details = explain(issues, 1000)
    assert len(issues) == 5
    assert details["raw_weight"] == 15
    assert details["weight"] == 8
    assert details["overlap"] == 7
    assert details["density"] == 8
    assert details["score"] == 92.59
    assert details["original_score"] == 86.96
    assert explain(list(reversed(issues)), 1000) == details


def test_no_merge_across_locations_or_independent_findings():
    items = [
        issue("R003"),
        issue("R006", 2),
        issue("R005", 1, "b.py"),
        issue("R002"),
        issue("R002"),
    ]
    assert explain(items, 100)["weight"] == 11
    assert evaluate([], 10) == 100
    assert evaluate([], 0) is None


@pytest.mark.parametrize("lines", [1, 100, 1000])
def test_more_severe_costs_more(lines):
    scores = [evaluate([issue(r)], lines) for r in ("R002", "R008", "R007")]
    assert 100 > scores[0] > scores[1] > scores[2] > 0


def test_demo_details_and_report():
    d = scan("examples")
    assert len(d["issues"]) == 8 and d["lines"] == 51
    assert d["scoring"]["raw_weight"] == 20
    assert d["scoring"]["weight"] == 16
    assert d["scoring"]["score"] == d["score"] == 24.17
    assert d["scoring"]["small_sample"]
    html = exports(d)["html"].decode()
    assert "24.17" in html and "20.32" in html and "结构" in html


def test_no_rules_and_partial_scan(tmp_path):
    data = scan("examples", Config(enabled=()))
    assert data["score"] is None and not data["issues"]
    (tmp_path / "ok.py").write_text("x = 1")
    (tmp_path / "bad.py").write_text("if :")
    data = scan(tmp_path)
    assert data["score"] == 100
    assert data["scoring"]["partial"]
    assert data["scoring"]["small_sample"]
