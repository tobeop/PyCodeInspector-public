import ast

FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)
LOOPS = (ast.For, ast.AsyncFor, ast.While)
BLOCKS = LOOPS + (ast.If, ast.With, ast.AsyncWith, ast.Try, ast.TryStar, ast.Match)


class Metrics(ast.NodeVisitor):
    def __init__(self):
        self.cc = 1
        self.depth = self.maximum = 0

    def visit(self, node):
        if isinstance(node, (ast.ClassDef, ast.Lambda, *FUNCTION)):
            return
        if isinstance(node, (ast.If, ast.ExceptHandler, *LOOPS)):
            self.cc += 1
        if isinstance(node, ast.BoolOp):
            self.cc += len(node.values) - 1
        if isinstance(node, BLOCKS):
            self.depth += 1
            self.maximum = max(self.depth, self.maximum)
            for child in ast.iter_child_nodes(node):
                # AST 把 elif 表示为 orelse 下的同列 If。
                same = (
                    isinstance(node, ast.If)
                    and isinstance(child, ast.If)
                    and child in node.orelse
                    and child.col_offset == node.col_offset
                )
                self.depth -= int(same)
                self.visit(child)
                self.depth += int(same)
            self.depth -= 1
        else:
            self.generic_visit(node)


def inspect(tree, cfg, report, *, nodes=None):
    if nodes is None:
        nodes = tuple(ast.walk(tree))
    metrics = []
    methods = {
        n
        for c in nodes
        if isinstance(c, ast.ClassDef)
        for n in c.body
        if isinstance(n, FUNCTION)
    }
    for fn in nodes:
        if not isinstance(fn, FUNCTION):
            continue
        visitor = Metrics()
        for stmt in fn.body:
            visitor.visit(stmt)
        args = fn.args
        pos = args.posonlyargs + args.args
        static = any(
            isinstance(d, ast.Name) and d.id == "staticmethod"
            for d in fn.decorator_list
        )
        receiver = (
            fn in methods and not static and pos and pos[0].arg in ("self", "cls")
        )
        count = len(pos) + len(args.kwonlyargs) - int(bool(receiver))
        length = fn.end_lineno - fn.lineno + 1
        metrics.append(
            dict(
                name=fn.name,
                line=fn.lineno,
                length=length,
                parameters=count,
                depth=visitor.maximum,
                complexity=visitor.cc,
            )
        )
        for rule, value, limit, unit, tip in [
            ("R003", length, cfg.length, "行", "把独立步骤提取成小函数。"),
            ("R004", count, cfg.params, "个参数", "把共同描述一个对象的参数合并。"),
            (
                "R005",
                visitor.maximum,
                cfg.depth,
                "层嵌套",
                "先处理边界情况并提前返回。",
            ),
            (
                "R006",
                visitor.cc,
                cfg.complexity,
                "点复杂度",
                "分离分支逻辑，并为各路径补充测试。",
            ),
        ]:
            if value > limit:
                report(rule, fn, f"{fn.name} 有 {value} {unit}，阈值为 {limit}", tip)
    return metrics
