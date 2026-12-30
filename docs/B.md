# 组员 B：变量检测优化及测试记录

负责人：组员 B  
开发分支：`feat/names`  
修改文件：`rules/names.py`、`tests/test_scope.py`、`docs/B.md`

## 任务范围

本次只处理 `R001` 未使用局部变量与 `R002` 未使用导入两条规则的作用域问题，并补充对应测试，不改动公共入口和其他规则。

## 问题复现

起始版本（main 提交 `d6797be`）在以下两个样例上存在误报：

1. 外层函数内导入的 `Path` 只用于内层函数的字符串注解：

   ```python
   def outer():
       from pathlib import Path
       def inner(x: 'Path'):
           return x
       return inner
   ```

   起始版本在**第 2 行**误报 `R002`（未发现对导入名 `Path` 的引用）。

2. 带类型标注的 `__all__` 导出 `pi`：

   ```python
   from math import pi
   __all__: list[str] = ['pi']
   ```

   起始版本在**第 1 行**误报 `R002`（未发现对导入名 `pi` 的引用）。

## 原因分析

### 1. 注解名称被统一记到了模块作用域

原来的 `annotation_names` 能从字符串注解和类型别名中解析出 `Path`、`X` 等名称，但随后统一执行：

```python
used[root].update(annotation_names(expr))
```

`used` 是按编译器符号表作用域分别维护的集合。样例一中 `from pathlib import Path` 属于 `outer` 的函数作用域，而名称被记到了模块作用域 `root`；检查导入时在 `used[outer]` 中找不到 `Path`，于是产生误报。

另外，函数参数和返回值注解在定义函数时会先在**外层作用域**求值，因此内层函数 `inner` 的注解应按 `outer` 的作用域解析，而不是按 `inner` 自己的局部作用域解析。

### 2. 带标注的 `__all__` 赋值没有被识别

原代码只判断了 `ast.Assign`：

```python
if isinstance(n, ast.Assign) and any(
    isinstance(x, ast.Name) and x.id == "__all__" for x in n.targets
):
```

而 `__all__: list[str] = ['pi']` 在 AST 中是 `ast.AnnAssign`，因此其导出列表未被处理，`pi` 被误判为未使用导入。

## 修复思路

1. 在符号表索引阶段记录父子作用域关系（`parents`），新增 `mark_used(scope, name)`：从注解所在的作用域向外解析名称；名称在某个函数或类作用域中为局部绑定时记入该作用域，自由变量继续向外层查找，全局名称记入模块作用域。这样保留“自由变量读取向上汇总”的原有机制，同时避免把函数内导入记到模块作用域。
2. 将注解收集放入 `Bindings` 访问器中：
   - `FunctionDef`/`AsyncFunctionDef` 的参数注解与返回值注解在切换到函数作用域之前按外层作用域解析；
   - 类定义进入类作用域，类中的变量注解按当前作用域解析；
   - 新增 `visit_AnnAssign` 处理变量注解，并沿用原赋值逻辑；
   - 类型别名 `Alias = t.Union['X', str]` 的识别也移入访问器，按赋值所在作用域解析；
   - 删除原先对整棵树 `ast.walk` 后统一写入 `used[root]` 的逻辑。
3. `__all__` 的静态导出同时支持 `ast.Assign` 和 `ast.AnnAssign`，仅在存在赋值值时读取字符串常量。

修复后，annotation 解析仍只针对注解和类型别名，不把普通字符串中的同名文本当作引用；原有 `__all__`、显式同名导入、`from __future__ import annotations`、`TYPE_CHECKING` 等行为保持不变。

## 新增测试

新增 `tests/test_scope.py`，覆盖 6 种情况：

| 用例 | 源码要点 | 期望 | 修复前 | 修复后 |
|---|---|---|---|---|
| 样例一 | 内层函数字符串注解引用外层函数内导入 | `R002` 无 | 第 2 行 | 无 |
| 样例二 | `__all__: list[str] = ['pi']` | `R002` 无 | 第 1 行 | 无 |
| 样例一反例 | 去掉 `: 'Path'` 改写为 `x` | `R002` 第 2 行 | 第 2 行 | 第 2 行 |
| 样例二反例 | `__all__: list[str] = []` | `R002` 第 1 行 | 第 1 行 | 第 1 行 |
| 参数遮蔽 | `import math` 后 `def f(math): return math` | `R002` 第 1 行 | 第 1 行 | 第 1 行 |
| 闭包读取 | 内层函数读取外层局部变量 `x` | `R001` 无 | 无 | 无 |

## 验证结果

在项目根目录执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_scope.py tests/test_annotations.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check rules/names.py tests/test_scope.py
.\.venv\Scripts\ruff.exe format --check rules/names.py tests/test_scope.py
```

实测结果：

- 定向测试：13 项全部通过（新增 6 项 + 原注解测试 7 项）。
- 全套测试：63 项全部通过（起始 57 项 + 新增 6 项）。
- Ruff 检查：通过；格式检查：通过。

## 与 Ruff 的判断口径差异

本项目 `R002` 根据文件内可见的名称引用判断导入是否被使用，能够处理字符串注解和类型别名中的前向引用，但无法可靠判断跨模块公开接口（例如仅因模块被外部导入而重新导出的名称）。Ruff 的 `F401` 依据配置和公开导出规则判断；即使同一位置两边都报警，也仍需人工确认是否为对外接口。该差异作为已知限制记录在报告中。

## 提交与复核

- 分支：`feat/names`
- 提交内容：修复 `rules/names.py` 的作用域归属与 `__all__` 注解赋值支持，补充 `tests/test_scope.py` 六项测试，记录本说明。
- 尚未解决的问题：跨模块公开接口无法自动确认；本次未重新采集外部仓库实验数据。
