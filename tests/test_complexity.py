from radon.complexity import cc_visit

from core.analyzer import analyze_source


def test_assert_only():
    src = "def f(x):\n    assert x > 0\n"
    ours = analyze_source(src)["functions"][0]["complexity"]
    other = cc_visit(src)[0].complexity
    # 手算：本项目不计 assert，起始值 1；Radon 对 assert 加 1，得到 2。
    assert ours == 1
    assert other == 2


def test_list_comprehension_only():
    src = "def f(items):\n    return [item for item in items]\n"
    ours = analyze_source(src)["functions"][0]["complexity"]
    other = cc_visit(src)[0].complexity
    # 手算：本项目不计推导式，得到 1；Radon 对一个生成器加 1，得到 2。
    assert ours == 1
    assert other == 2


def test_conditional_expression_only():
    src = "def f(flag):\n    return 1 if flag else 0\n"
    ours = analyze_source(src)["functions"][0]["complexity"]
    other = cc_visit(src)[0].complexity
    # 手算：本项目不计条件表达式，得到 1；Radon 把它按 If 加 1，得到 2。
    assert ours == 1
    assert other == 2


def test_plain_if_control():
    src = "def f(flag):\n    if flag:\n        return 1\n    return 0\n"
    ours = analyze_source(src)["functions"][0]["complexity"]
    other = cc_visit(src)[0].complexity
    # 对照：普通 if 两边都从 1 加 1，均得到 2。
    assert ours == 2
    assert other == 2
