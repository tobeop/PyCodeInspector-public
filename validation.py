"""用预先标注的教学样例评估八条规则。样例作为字符串分析，不会执行。"""

import json
from collections import Counter
from pathlib import Path

from core.analyzer import analyze_source


def nested(n):
    return (
        "def f(x):\n"
        + "".join("    " * i + "if x:\n" for i in range(1, n + 1))
        + "    " * (n + 1)
        + "return x"
    )


# 每个元组依次是目标规则、应否报警、场景、输入代码。每个样例只对目标规则计一次。
CASES = [
    ("R001", True, "遗漏使用返回值", "def f():\n    result = work()\n    return 0"),
    ("R001", True, "带类型的局部赋值", "def f():\n    total: float = 0.0"),
    ("R001", False, "表达式读取", "def f():\n    n = 2\n    return n + 1"),
    ("R001", False, "闭包读取", "def f():\n    n = 2\n    return lambda: n"),
    ("R002", True, "只导入", "import json as js\nprint(1)"),
    ("R002", True, "未使用的成员", "from os import path\nprint('path')"),
    ("R002", False, "函数使用外部导入", "import sys\ndef f(): return sys.version"),
    ("R002", False, "公开导出", "from math import sqrt\n__all__ = ['sqrt']"),
    ("R003", True, "超过一行", "def f():\n" + "    work()\n" * 50),
    ("R003", True, "异步长函数", "async def f():\n" + "    await work()\n" * 56),
    ("R003", False, "恰好五十行", "def f():\n" + "    work()\n" * 49),
    (
        "R003",
        False,
        "两个短函数",
        (
            "def first():\n"
            + "    work()\n" * 28
            + "def second():\n"
            + "    work()\n" * 28
        ),
    ),
    ("R004", True, "六个具名参数", "def f(a,b,c,d,e,f): pass"),
    ("R004", True, "关键字参数同样计数", "def f(a,b,c,*,d,e,f): pass"),
    ("R004", False, "方法接收者除外", "class C:\n    def f(self,a,b,c,d,e): pass"),
    ("R004", False, "五个参数", "def f(a,b,c,d,e): pass"),
    ("R005", True, "五层嵌套", nested(5)),
    ("R005", True, "六层嵌套", nested(6)),
    ("R005", False, "恰好四层", nested(4)),
    (
        "R005",
        False,
        "多个同级分支",
        "def f(x):\n    if x: pass\n" + "    elif x: pass\n" * 5,
    ),
    ("R006", True, "十个判断", "def f(x):\n" + "    if x: pass\n" * 10),
    ("R006", True, "短路运算", "def f(x): return " + " and ".join(["x"] * 11)),
    ("R006", False, "复杂度恰好十", "def f(x):\n" + "    if x: pass\n" * 9),
    ("R006", False, "无判断", "def f(x): return x + 1"),
    ("R007", True, "共享列表", "def f(log=[]): log.append(1)"),
    ("R007", True, "关键字默认字典", "def f(*,cfg={}): return cfg"),
    ("R007", False, "不可变元组", "def f(items=(1,2)): return items"),
    ("R007", False, "调用时新建", "def f(x=None): return [] if x is None else x"),
    ("R008", True, "抛异常后继续", "def f():\n    raise ValueError\n    work()"),
    (
        "R008",
        True,
        "两分支都返回",
        "def f(x):\n    if x: return x\n    else: return 0\n    work()",
    ),
    ("R008", False, "只有单侧退出", "def f(x):\n    if x: return x\n    work()"),
    ("R008", False, "循环结束后执行", "for x in xs:\n    break\nprint('done')"),
    # 压力样例按代码含义标注，保留检测范围以外的边界。
    ("R001", True, "解包时 y 未读取", "def f(pair):\n    x, y = pair\n    return x"),
    ("R002", False, "通过全局字典读取导入", "import math\nprint(globals()['math'].pi)"),
    (
        "R007",
        False,
        "同名函数实际返回元组",
        "def list(): return ()\ndef f(x=list()): return x",
    ),
    (
        "R008",
        True,
        "执行清理后仍必然退出",
        "def f():\n    try: return 1\n    finally: clean()\n    work()",
    ),
]


def evaluate_cases():
    rows = []
    for idx, (rule, expected, label, source) in enumerate(CASES, 1):
        hits = analyze_source(source)["issues"]
        actual = any(i["rule"] == rule for i in hits)
        outcome = ("T" if actual == expected else "F") + ("P" if actual else "N")
        rows.append(
            {
                "id": idx,
                "rule": rule,
                "label": label,
                "expected": expected,
                "actual": actual,
                "outcome": outcome,
                "source": source,
            }
        )
    count = Counter(r["outcome"] for r in rows)
    tp, fp, fn = count["TP"], count["FP"], count["FN"]
    return {
        "counts": dict(count),
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "cases": rows,
    }


if __name__ == "__main__":
    results = evaluate_cases()
    Path("results").mkdir(exist_ok=True)
    Path("results/cases.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(
        results["counts"],
        "precision",
        results["precision"],
        "recall",
        results["recall"],
    )
    for row in results["cases"]:
        if row["outcome"].startswith("F"):
            print(row["id"], row["rule"], row["label"], row["outcome"])
