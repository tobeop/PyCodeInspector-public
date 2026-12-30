# 组员 B：变量检测优化及测试记录

- 负责人为组员 B，开发分支为 `feat/names`。
- 本次修改涉及 `rules/names.py`、`tests/test_scope.py`、`docs/B.md`。

## 任务范围

本次只处理 `R001` 未使用局部变量与 `R002` 未使用导入两条规则的作用域问题，并补充对应测试，不改动公共入口和其他规则。

## 问题复现

起始版本（main 提交 `dc012d4`）在以下两个样例上存在误报：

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

检查参数与返回值注解时，工具按函数定义处的作用域记录静态引用。字符串和推迟求值的注解不一定在定义时解析，本项目不执行这些表达式。

### 2. 带标注的 `__all__` 赋值没有被识别

原代码只判断了 `ast.Assign`：

```python
if isinstance(n, ast.Assign) and any(
    isinstance(x, ast.Name) and x.id == "__all__" for x in n.targets
):
```

而 `__all__: list[str] = ['pi']` 在 AST 中是 `ast.AnnAssign`，因此其导出列表未被处理，`pi` 被误判为未使用导入。

### 3. 方法内定义的函数遇到同名类属性

在提交 `35a6bd1` 中，下面的样例会在第 1 行误报 `R002`。

```python
from decimal import Decimal
class Example:
    Decimal = str
    def make(self):
        def f(x: 'Decimal'): return x
        return f
```

向外查找时，原实现停在 `Example.Decimal`。按照 [Python 3.11 的名称解析规则](https://docs.python.org/zh-cn/3.11/reference/executionmodel.html#resolution-of-names)，方法内的函数查找外部名称时要跳过中间的类命名空间。修复后第 1 行的导入被识别为已使用。直接在类体中书写的变量注解仍能引用该类里已经定义的名称。

## 修复思路

1. 在符号表中记录父子关系。解析注解名称时从当前作用域出发，跳过途经的外层类，继续检查外层函数和模块。同步和异步函数都在进入其局部作用域前处理签名注解。
2. 先按赋值节点记录变量注解及类型别名中的类型表达式。访问语句时才按所在作用域标记名称。可选参数 `nodes` 接收组长分支共享的节点序列，未传入时沿用 `ast.walk(tree)`。普通字符串不会当作类型引用。
3. 模块级 `__all__` 的静态导出同时支持 `ast.Assign` 和 `ast.AnnAssign`，仅在有赋值时收集字符串常量。

## 新增测试

组员 B 的提交 `35a6bd1` 增加了以下 6 项测试。修复前的对照版本为 `dc012d4`。

| 用例 | 源码要点 | 期望 | 修复前 | 修复后 |
|---|---|---|---|---|
| 样例一 | 内层函数字符串注解引用外层函数内导入 | `R002` 无 | 第 2 行 | 无 |
| 样例二 | `__all__: list[str] = ['pi']` | `R002` 无 | 第 1 行 | 无 |
| 样例一反例 | 去掉 `: 'Path'` 改写为 `x` | `R002` 第 2 行 | 第 2 行 | 第 2 行 |
| 样例二反例 | `__all__: list[str] = []` | `R002` 第 1 行 | 第 1 行 | 第 1 行 |
| 参数遮蔽 | `import math` 后 `def f(math): return math` | `R002` 第 1 行 | 第 1 行 | 第 1 行 |
| 闭包读取 | 内层函数读取外层局部变量 `x` | `R001` 无 | 无 | 无 |

组长复核时追加 4 项回归测试。下表给出同一组测试在修复前后的 `R002` 报警行号。

| 场景 | 35a6bd1 | 修复后 |
|---|---|---|
| 方法内层函数的注解引用与类属性同名的模块导入 | 第 1 行 | 无 |
| 类体中的变量注解直接使用类内同名绑定 | 第 1 行 | 第 1 行 |
| 跨过类后优先引用外层函数内的导入 | 第 1、3 行 | 第 1 行 |
| 带标注的类型别名引用函数内导入 | 无 | 无 |

## 验证结果

在项目根目录执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_scope.py tests/test_annotations.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check rules/names.py tests/test_scope.py
.\.venv\Scripts\ruff.exe format --check rules/names.py tests/test_scope.py
```

| 版本 | 作用域及注解测试 | 全套测试 |
|---|---:|---:|
| 组员 B 初次提交 35a6bd1 | 13 项通过 | 63 项通过 |
| 追加回归测试并修复后 | 17 项通过 | 67 项通过 |

在 `35a6bd1` 上先运行追加的 4 项测试，2 项失败、2 项通过。修复后全部通过，Ruff 检查和格式检查也均通过。

## 与 Ruff 的判断口径差异

本项目 `R002` 根据文件内可见的名称引用判断导入是否被使用，能够处理字符串注解和类型别名中的前向引用，但无法可靠判断跨模块公开接口（例如仅因模块被外部导入而重新导出的名称）。Ruff 的 `F401` 依据配置和公开导出规则判断；即使同一位置两边都报警，也仍需人工确认是否为对外接口。该差异作为已知限制记录在报告中。

## 提交与复核

- 分支：`feat/names`
- 原始 6 项测试及修复保留在 `35a6bd1`。后续提交修复跨类查找并补充 4 项测试，未改动其他规则和实验数据文件。
- 本组测试没有单独验证所有 `global`、`nonlocal` 或异常变量重绑定情况。跨模块公开接口仍需人工判断。
