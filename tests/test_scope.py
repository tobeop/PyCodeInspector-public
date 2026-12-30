from core.analyzer import analyze_source


def lines(source, rule):
    return [
        issue["line"]
        for issue in analyze_source(source)["issues"]
        if issue["rule"] == rule
    ]


def test_nested_function_string_annotation_uses_outer_import():
    source = (
        "def outer():\n"
        "    from pathlib import Path\n"
        "    def inner(x: 'Path'):\n"
        "        return x\n"
        "    return inner\n"
    )
    assert lines(source, "R002") == []


def test_annotated_all_exports_import():
    source = "from math import pi\n__all__: list[str] = ['pi']\n"
    assert lines(source, "R002") == []


def test_nested_function_without_annotation_reports_import():
    source = (
        "def outer():\n"
        "    from pathlib import Path\n"
        "    def inner(x):\n"
        "        return x\n"
        "    return inner\n"
    )
    assert lines(source, "R002") == [2]


def test_empty_annotated_all_does_not_export():
    source = "from math import pi\n__all__: list[str] = []\n"
    assert lines(source, "R002") == [1]


def test_parameter_shadowing_module_still_reports_import():
    source = "import math\ndef f(math): return math\n"
    assert lines(source, "R002") == [1]


def test_closure_read_marks_outer_variable_used():
    source = (
        "def outer():\n"
        "    x = 1\n"
        "    def inner():\n"
        "        return x\n"
        "    return inner\n"
    )
    assert lines(source, "R001") == []
