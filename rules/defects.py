import ast


def stops(stmt):
    if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
        return True
    if isinstance(stmt, ast.If):
        return any(map(stops, stmt.body)) and any(map(stops, stmt.orelse))
    return False


def check(tree, report, *, nodes=None):
    for n in nodes if nodes is not None else ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for d in n.args.defaults + n.args.kw_defaults:
                if isinstance(
                    d,
                    (
                        ast.List,
                        ast.Dict,
                        ast.Set,
                        ast.ListComp,
                        ast.SetComp,
                        ast.DictComp,
                    ),
                ) or (
                    isinstance(d, ast.Call)
                    and isinstance(d.func, ast.Name)
                    and d.func.id in {"list", "dict", "set"}
                ):
                    report(
                        "R007",
                        d,
                        "默认值可能在多次调用间共享",
                        "若需要每次创建新对象，可用 None 作默认值并在函数内初始化。",
                    )
        for field in ("body", "orelse", "finalbody"):
            block = getattr(n, field, None)
            if isinstance(block, list):
                for previous, statement in zip(block, block[1:]):
                    if stops(previous):
                        report(
                            "R008",
                            statement,
                            f"第 {previous.lineno} 行开始的语句已终止此路径",
                            "检查退出条件或移除不可达语句。",
                        )
                        break
