import pytest

from core.analyzer import analyze_source


@pytest.mark.parametrize(
    "source,expected",
    [
        ("def list(): return ()\ndef f(values=list()): pass", []),
        ("def f(values=list()): pass\ndef list(): return ()", [1]),
        ("def dict(): return {}\ndef f(values=dict()): pass", [2]),
        ("def set(): return None\ndef f(values=set()): pass", []),
        (
            "def list(): return ()\nfrom builtins import list\ndef f(values=list()): pass",
            [3],
        ),
        ("def list(): return ()\ndef f(values=[]): pass", [2]),
        ("def list(): return ()\nclass C:\n def f(self, x=list()): pass", []),
    ],
)
def test_default_binding_order(source, expected):
    hits = analyze_source(source)["issues"]
    assert [i["line"] for i in hits if i["rule"] == "R007"] == expected


@pytest.mark.parametrize(
    "block,expected",
    [
        ("try: return 1\nfinally: clean()", True),
        ("try: work()\nfinally: return 1", True),
        ("try: return 1\nexcept ValueError: pass", False),
        ("try: work()\nexcept ValueError: return 0", False),
        ("try: work()\nexcept ValueError: return 0\nelse: return 1", True),
        ("try: raise ValueError\nexcept ValueError: return 0\nfinally: clean()", True),
        ("try: work()\nfinally: clean()", False),
    ],
)
def test_try_paths(block, expected):
    source = "def f():\n    " + block.replace("\n", "\n    ") + "\n    done()"
    hits = analyze_source(source)["issues"]
    assert any(i["rule"] == "R008" for i in hits) == expected
