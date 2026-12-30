import ast
import symtable


def check(tree, source, report, filename, *, nodes=None):
    # 编译器符号表决定名称绑定，AST 保留定义位置，二者通过作用域定位。
    root = symtable.symtable(source, filename, "exec")
    tables = {}
    parents = {}
    used = {root: set()}

    def index(t):
        reads = used.setdefault(t, set())
        for sym in t.get_symbols():
            if sym.is_referenced():
                reads.add(sym.get_name())
                if sym.is_global():
                    used[root].add(sym.get_name())
        for child in t.get_children():
            tables[(child.get_name(), child.get_lineno())] = child
            parents[child] = t
            reads.update(index(child))
        return {
            s.get_name()
            for s in t.get_symbols()
            if s.is_free() and s.get_name() in reads
        }

    index(root)

    for n in tree.body:
        targets = (
            n.targets
            if isinstance(n, ast.Assign)
            else [n.target]
            if isinstance(n, ast.AnnAssign)
            else []
        )
        if any(isinstance(x, ast.Name) and x.id == "__all__" for x in targets):
            if n.value is None:
                continue
            used[root].update(
                c.value
                for c in ast.walk(n.value)
                if isinstance(c, ast.Constant) and isinstance(c.value, str)
            )

    # 推迟求值的注解不会完整出现在符号表里，单独读取注解中的名称。
    def annotation_names(expr, level=0):
        for node in ast.walk(expr):
            if isinstance(node, ast.Name):
                yield node.id
            elif (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and level < 2
            ):
                try:
                    nested = ast.parse(node.value, mode="eval")
                except (SyntaxError, ValueError):
                    continue
                yield from annotation_names(nested, level + 1)

    # 从注解出现的作用域向外查找。
    def mark_used(scope, name):
        current = scope
        while current is not None:
            # 类体内的注解可以使用当前类名空间，方法内部的查找则跳过外层类。
            if current is not scope and current.get_type() == "class":
                current = parents.get(current)
                continue
            if name in current.get_identifiers():
                symbol = current.lookup(name)
                if symbol.is_local() or current is root:
                    used[current].add(name)
                    return
                if symbol.is_global():
                    used[root].add(name)
                    return
            current = parents.get(current)
        used[root].add(name)

    def parameter_annotations(node):
        args = node.args
        for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs):
            if arg.annotation is not None:
                yield arg.annotation
        for arg in (args.vararg, args.kwarg):
            if arg is not None and arg.annotation is not None:
                yield arg.annotation
        if node.returns is not None:
            yield node.returns

    # 先找出赋值中的注解和类型别名，访问赋值语句时再按它的作用域解析名称。
    def alias_annotations(value):
        if not isinstance(value, ast.Subscript):
            return
        base = value.value
        typed = (
            isinstance(base, ast.Attribute)
            and isinstance(base.value, ast.Name)
            and base.value.id in typing_modules
            and base.attr not in {"Literal", "Annotated"}
        )
        if typed or (
            isinstance(base, ast.Name)
            and base.id in typing_names - {"Literal", "Annotated"}
        ):
            yield value.slice

    assignment_hints = {}
    typing_modules = {"typing", "typing_extensions"}
    typing_names = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            typing_modules.update(
                a.asname or a.name for a in stmt.names if a.name in typing_modules
            )
        elif isinstance(stmt, ast.ImportFrom) and stmt.module in typing_modules:
            typing_names.update(a.asname or a.name for a in stmt.names)
    for node in nodes if nodes is not None else ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Subscript):
            assignment_hints[node] = tuple(alias_annotations(node.value))
        elif isinstance(node, ast.AnnAssign):
            assignment_hints[node] = (node.annotation, *alias_annotations(node.value))

    class Bindings(ast.NodeVisitor):
        def __init__(self):
            self.scope = root
            self.imports = {}
            self.variables = {}

        def visit_FunctionDef(self, n):
            for expr in parameter_annotations(n):
                for name in annotation_names(expr):
                    mark_used(self.scope, name)
            self.visit_scope(n)

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_ClassDef(self, n):
            self.visit_scope(n)

        def visit_scope(self, n):
            old = self.scope
            self.scope = tables.get((n.name, n.lineno))
            if self.scope:
                for stmt in n.body:
                    self.visit(stmt)
            self.scope = old

        def visit_Import(self, n):
            if (
                self.scope.get_type() == "class"
                or getattr(n, "module", None) == "__future__"
            ):
                return
            for a in n.names:
                if a.name != "*" and a.asname != a.name:
                    name = a.asname or a.name.split(".")[0]
                    self.imports[(self.scope, name)] = a

        visit_ImportFrom = visit_Import

        def visit_Assign(self, n):
            for expr in assignment_hints.get(n, ()):
                for name in annotation_names(expr):
                    mark_used(self.scope, name)
            if self.scope.get_type() == "function":
                for t in n.targets if isinstance(n, ast.Assign) else [n.target]:
                    if isinstance(t, ast.Name) and n.value and not t.id.startswith("_"):
                        self.variables.setdefault((self.scope, t.id), t)

        visit_AnnAssign = visit_Assign

        def visit_AugAssign(self, n):
            if isinstance(n.target, ast.Name):
                used[self.scope].add(n.target.id)
            self.generic_visit(n)

    b = Bindings()
    b.visit(tree)
    for (scope, name), node in b.imports.items():
        if name not in used[scope]:
            report(
                "R002",
                node,
                f"未发现对导入名 {name} 的引用",
                "检查公开导出及初始化副作用，再决定是否移除。",
            )
    for (scope, name), node in b.variables.items():
        if (
            name in used[scope]
            or name not in scope.get_identifiers()
            or "locals" in used[scope]
        ):
            continue
        sym = scope.lookup(name)
        if sym.is_local() and not sym.is_parameter():
            report(
                "R001",
                node,
                f"局部变量 {name} 赋值后未读取",
                "检查是否漏用了结果，保留必要的函数调用。",
            )
