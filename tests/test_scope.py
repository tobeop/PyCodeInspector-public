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


def test_method_nested_annotation_skips_class_attribute():
    source = (
        "from decimal import Decimal\n"
        "class Example:\n"
        "    Decimal = str\n"
        "    def make(self):\n"
        "        def f(x: 'Decimal'): return x\n"
        "        return f\n"
    )
    assert lines(source, "R002") == []


def test_annotation_in_class_body_keeps_class_binding():
    source = (
        "from decimal import Decimal\n"
        "class Example:\n"
        "    Decimal = str\n"
        "    value: Decimal\n"
    )
    assert lines(source, "R002") == [1]


def test_method_annotation_finds_enclosing_function_before_module():
    source = (
        "from decimal import Decimal as T\n"
        "def outer():\n"
        "    from pathlib import Path as T\n"
        "    class Example:\n"
        "        T = str\n"
        "        def make(self):\n"
        "            def f() -> 'T': return None\n"
        "            return f\n"
        "    return Example\n"
    )
    assert lines(source, "R002") == [1]


def test_annotated_type_alias_resolves_import_in_its_function():
    source = (
        "import typing as t\n"
        "def make_alias():\n"
        "    from pathlib import Path\n"
        "    Alias: t.TypeAlias = t.Union['Path', str]\n"
        "    return Alias\n"
    )
    assert lines(source, "R002") == []
