import pytest
from core.analyzer import analyze_source


@pytest.mark.parametrize(
    "code,unused",
    [
        ("import os\ndef f(x: 'os.PathLike'): pass", False),
        (
            "from __future__ import annotations\nfrom a import X\ndef f() -> X: pass",
            False,
        ),
        ("from a import X\ny: list['X'] = []", False),
        ("import typing as t\nfrom a import X\nAlias=t.Union['X',str]", False),
        ("from typing import Union\nfrom a import X\nAlias=Union['X',str]", False),
        ("from a import X\nprint('X')", True),
        (
            "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n from a import X\ndef f()->'X':pass",
            False,
        ),
    ],
)
def test_references(code, unused):
    assert any(i["rule"] == "R002" for i in analyze_source(code)["issues"]) == unused
