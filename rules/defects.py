import ast

CONTAINERS = {"list", "dict", "set"}


def stops(stmt):
    if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
        return True
    if isinstance(stmt, ast.If):
        return any(map(stops, stmt.body)) and any(map(stops, stmt.orelse))
    if isinstance(stmt, (ast.Try, ast.TryStar)):
        # finally 一定运行。否则，正常路径和所有被捕获的异常路径都要终止。
        if any(map(stops, stmt.finalbody)):
            return True
        exits = any(map(stops, stmt.body)) or any(map(stops, stmt.orelse))
        return exits and all(any(map(stops, handler.body)) for handler in stmt.handlers)
    return False


def immutable_factory(tree, call):
    """只确认定义在前、无装饰器且直接返回不可变字面量的同名函数。"""
    name = call.func.id
    known = False
    for stmt in tree.body:
        if stmt.lineno >= call.lineno:
            break
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if stmt.name == name:
                known = (
                    isinstance(stmt, ast.FunctionDef)
                    and not stmt.decorator_list
                    and len(stmt.body) == 1
                    and isinstance(stmt.body[0], ast.Return)
                    and immutable_value(stmt.body[0].value)
                )
        elif isinstance(stmt, (ast.Import, ast.ImportFrom)):
            if any((a.asname or a.name) in (name, "*") for a in stmt.names):
                known = False
        elif known and any(
            isinstance(n, ast.Name)
            and n.id == name
            and isinstance(n.ctx, (ast.Store, ast.Del))
            for n in ast.walk(stmt)
        ):
            known = False
    return known


def immutable_value(expr):
    return isinstance(expr, ast.Constant) or (
        isinstance(expr, ast.Tuple) and all(map(immutable_value, expr.elts))
    )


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
                    and d.func.id in CONTAINERS
                    and not immutable_factory(tree, d)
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
