import pytest
from core.analyzer import analyze_source, scan
from core.models import Config, RULES
from visualization.report import exports


@pytest.mark.parametrize(
    "rule,source,hit",
    [
        ("R001", "def f():\n x=1", True),
        ("R001", "def f():\n x=1\n return x", False),
        ("R001", "def f():\n _x=1", False),
        ("R001", "x=1", False),
        ("R001", "def f():\n x=1\n def g():return x\n return g", False),
        ("R001", "def f():\n x=1\ndef g():\n x=2\n return x", True),
        ("R001", "def f():\n x=0\n x+=1", False),
        ("R001", "def f():\n x:int=3", True),
        ("R001", "def f():\n global x\n x=3", False),
        ("R001", "def f():\n x=1\n return [x*i for i in range(2)]", False),
        ("R002", "import sys", True),
        ("R002", "import os.path\nos.path.exists('')", False),
        ("R002", "import os as o\nprint(o)", False),
        ("R002", "import math\ndef f():return math.pi", False),
        ("R002", "from math import pi\n__all__=['pi']", False),
        ("R002", "from math import pi as pi", False),
        ("R002", "from math import *", False),
        ("R002", "from __future__ import annotations", False),
        ("R002", "import os\ndef f(os): return os", True),
        ("R002", "def f():\n import math", True),
        ("R003", "def f():\n" + " pass\n" * 49, False),
        ("R003", "def f():\n" + " pass\n" * 50, True),
        ("R004", "def f(a,b,c,d,e):pass", False),
        ("R004", "def f(a,b,c,d,e,*,f):pass", True),
        ("R004", "class C:\n def f(self,a,b,c,d,e):pass", False),
        ("R004", "def f(self,a,b,c,d,e):pass", True),
        ("R004", "async def f(a,b,c,d,e,f):pass", True),
        ("R005", "def f():\n if a:\n  if b:\n   if c:\n    if d:pass", False),
        (
            "R005",
            "def f():\n if a:\n  if b:\n   if c:\n    if d:\n     if e:pass",
            True,
        ),
        ("R006", "def f():\n" + " if a:pass\n" * 9, False),
        ("R006", "def f():\n" + " if a:pass\n" * 10, True),
        ("R007", "def f(x=[]):pass", True),
        ("R007", "def f(x=None):pass", False),
        ("R007", "def f(*,x={}):pass", True),
        ("R007", "def f(x=set()):pass", True),
        ("R007", "def f(x=()):pass", False),
        ("R008", "def f():\n return 1\n print(2)", True),
        ("R008", "def f():\n if x:return 1\n print(2)", False),
        ("R008", "def f():\n if x:return 1\n else:raise ValueError\n print(2)", True),
        ("R008", "for i in a:\n continue\n print(i)", True),
        ("R008", "for i in a:\n break\n print(i)", True),
        ("R008", "try:\n raise ValueError\nexcept:\n pass", False),
    ],
)
def test_rule(rule, source, hit):
    data = analyze_source(source)
    assert any(i["rule"] == rule for i in data["issues"]) == hit


def test_if_chain():
    f = analyze_source("def f():\n if a and b and c: pass\n elif d:pass")["functions"][
        0
    ]
    assert (f["depth"], f["complexity"]) == (1, 5)


def test_nested():
    outer, inner = analyze_source("def outer():\n def inner():\n  if a:pass")[
        "functions"
    ]
    assert outer["complexity"] == 1 and inner["complexity"] == 2


def test_disabled():
    assert not analyze_source("import os", cfg=Config(enabled=()))["issues"]


def test_demo():
    d = scan("examples")
    assert {i["rule"] for i in d["issues"]} == set(RULES)
    assert not d["errors"]


def test_bad_file(tmp_path):
    (tmp_path / "ok.py").write_text("# empty\n\nx=1\n")
    (tmp_path / "bad.py").write_text("if :")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "ignore.py").write_text("import os")
    d = scan(tmp_path)
    assert len(d["errors"]) == 1 and d["score"] == 100 and d["lines"] == 1


def test_empty(tmp_path):
    assert scan(tmp_path)["score"] is None


def test_escape(tmp_path):
    p = tmp_path / "data.py"
    p.write_text("import sys # <script>alert(1)</script>")
    output = exports(scan(p))
    assert b"<script>" not in output["html"]
    assert b"&lt;script&gt;" in output["html"]
    assert output["csv"].startswith(b"\xef\xbb\xbf")
