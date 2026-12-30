# 组员 C · 圈复杂度对照实验

- 分支：`feat/metrics`（远端已有该分支，与 `main` 同起点提交 `d6797be`）
- 修改范围：新增 `tests/test_complexity.py`、`docs/C.md`；未修改 `rules/structure.py` 和 `results/benchmark.json`
- 本机环境：Windows、Python 3.11.18、pytest 9.2.0、radon 6.0.1、ruff 0.17.8；依赖按 `requirements.txt` 安装。起始报告记录的环境为 Python 3.11.4，依赖版本相同。

## 1. 两个工具的计数口径

两个工具都从 1 开始，但累加的 AST 节点不同。

- **本项目的计数方法**　`rules/structure.py` 中的 `Metrics.visit` 对每个 `ast.If`、`ast.For`、`ast.AsyncFor`、`ast.While`、`ast.ExceptHandler` 加 1，对 `ast.BoolOp` 加上操作数个数减 1。断言、推导式生成器和三元表达式本身不加分。内层函数、Lambda 和类单独处理。
- **区分 AST 层级与计量规则**　Python 将 `elif` 表示为前一个 `ast.If` 的 `orelse` 列表中的另一个 `ast.If`。本项目按两个判断分别增加复杂度，计算最大嵌套深度时才把同列的 `elif` 视作同层。例如，只有一个 `if`、一个 `elif` 和一个 `else` 的简单函数，复杂度为 3，最大嵌套深度为 1。
- **Radon 6.0.1 的 `ComplexityVisitor`**：`If` 和 `IfExp` 各加 1；每个推导式生成器（`comprehension`）加“其 `if` 过滤条件个数加 1”；`Assert` 默认加 1（`no_assert=True` 时不计）；`BoolOp`、循环等也会计数。

本任务只复核两者不一致的三个指定函数，不逐个分析 `results/benchmark.json` 中的全部 112 个差异。

## 2. 三个真实函数的对照

| 项目（版本） | 文件、行号与函数 | 手算过程（本项目 / Radon） | 两工具数值（本项目 / Radon） | 差异原因 | 是否建议调整 |
|---|---|---|---|---|---|
| Requests v2.32.3 | `src/requests/__init__.py:58`，模块级 `check_compatibility` | 本项目：1 + 4 个 `If` = 5；Radon：1 + 4 个 `If` + 5 个 `Assert` = 10 | 记录值 5 / 10；本机复跑 5 / 10 | 5 个 `assert`（L60、L70、L72、L79、L84）被 Radon 各计 1，本项目不计 `assert` | 本轮不建议调整 |
| Flask 3.1.0 | `src/flask/json/tag.py:140`，`TagTuple.to_json` | 本项目：无 `If`、循环或布尔运算，得到 1；Radon：1 + 1 个推导式生成器 = 2 | 记录值 1 / 2；本机复跑 1 / 2 | L141 的列表推导式含 1 个生成器、无 `if` 过滤；Radon 对它加 1，本项目不计推导式 | 本轮不建议调整 |
| Click 8.1.8 | `src/click/shell_completion.py:375`，`ZshComplete.format_completion` | 本项目：不计 f-string 内的 `IfExp`，得到 1；Radon：1 + 1 个 `IfExp` = 2 | 记录值 1 / 2；本机复跑 1 / 2 | L376 的 `item.help if item.help else '_'` 是三元条件表达式；Radon 按 `If` 计 1，本项目只计语句级 `If`，不计 `IfExp` | 本轮不调整；若以后统一到 Radon 口径，可优先评估三元表达式 |

### 2.1 Requests v2.32.3 · `check_compatibility`

固定版本：[psf/requests@0e322af](https://github.com/psf/requests/blob/0e322af87745eff34caffe4df68456ebc20d9068/src/requests/__init__.py#L58)，函数范围为第 58–90 行。关键决策点如下（省略赋值语句）：

```python
    assert urllib3_version != ["dev"]        # L60，assert 1
    if len(urllib3_version) == 2:            # L63，If 1
        urllib3_version.append("0")
    assert major >= 1                        # L70，assert 2
    if major == 1:                           # L71，If 2
        assert minor >= 21                   # L72，assert 3
    if chardet_version:                      # L75，If 3
        assert (3, 0, 2) <= (...) < (6, 0, 0)  # L79，assert 4
    elif charset_normalizer_version:         # L80，elif 在 AST 中也是 If 4
        assert (2, 0, 0) <= (...) < (4, 0, 0)  # L84，assert 5
    else:
        warnings.warn(...)                   # else 不加复杂度
```

- 函数内有 4 个 `ast.If` 节点（含 L80 的 `elif`）和 5 个 `ast.Assert` 节点，没有循环、布尔运算、推导式或三元表达式。
- 本项目：`1 + 4 = 5`。Radon：`1 + 4 + 5 = 10`。差值正好是 5 个 `assert`，不是 `elif` 或布尔运算造成。
- 在这个函数里，L80 的 `elif` 是 L75 的 `If.orelse` 中的子节点。五条 `assert` 是否计入取决于静态分析工具的规则，复核结果见第 5 节。

### 2.2 Flask 3.1.0 · `TagTuple.to_json`

固定版本：[pallets/flask@ab81496](https://github.com/pallets/flask/blob/ab8149664182b662453a563161aa89013c806dc9/src/flask/json/tag.py#L140)，函数范围为第 140–141 行：

```python
class TagTuple(JSONTag):
    def to_json(self, value: t.Any) -> t.Any:  # L140
        return [self.serializer.tag(item) for item in value]  # L141
```

该文件有多个同名 `to_json`，必须按文件、定义行和函数名定位；本案例选择的是第 140 行的 `TagTuple.to_json`。函数体只有一个 `ast.ListComp`，其中包含 1 个 `comprehension` 生成器，且没有 `if` 过滤条件。本项目没有计入推导式节点，得到 `1`；Radon 对该生成器加 `1 + 0 = 1`，得到 `2`。差异仅来自列表推导式的计数口径。

### 2.3 Click 8.1.8 · `ZshComplete.format_completion`

固定版本：[pallets/click@934813e](https://github.com/pallets/click/blob/934813e4d421071a1b3db3973c02fe2721359a6e/src/click/shell_completion.py#L375)，函数范围为第 375–376 行：

```python
class ZshComplete(ShellComplete):
    def format_completion(self, item: CompletionItem) -> str:  # L375
        return f"{item.type}\n{item.value}\n{item.help if item.help else '_'}"  # L376
```

该文件也有多个 `format_completion`，第 353 行的同名方法不含三元表达式；本案例按行号选择第 375 行的 `ZshComplete.format_completion`。f-string 中的 `item.help if item.help else '_'` 生成一个 `ast.IfExp` 节点，没有语句级 `If`。本项目对 `IfExp` 不加复杂度，得到 `1`；Radon 把 `IfExp` 当作 `If` 加 1，得到 `2`。差异来自三元条件表达式。

## 3. 四个最小样例与自动化测试

`tests/test_complexity.py` 中的四个样例各只定义一个函数，源码字符串都赋给 `src`；每个测试在用 `analyze_source(...)["functions"][0]["complexity"]` 和 `cc_visit(src)[0].complexity` 实测后，分别对本项目和 Radon 的手算值写出明确的 `assert`。结果不是从 `results/benchmark.json` 读取的，而是本次运行新测的。

| 测试函数 | 样例中的唯一结构 | 本项目手算 / 实测 | Radon 手算 / 实测 | 说明 |
|---|---|---|---|---|
| `test_assert_only` | `assert x > 0` | 1 / 1 | 1 + 1 = 2 / 2 | 只有 Radon 计 `assert` |
| `test_list_comprehension_only` | `[item for item in items]` | 1 / 1 | 1 + 1 = 2 / 2 | 只有 Radon 计 1 个推导式生成器 |
| `test_conditional_expression_only` | `1 if flag else 0` | 1 / 1 | 1 + 1 = 2 / 2 | 只有 Radon 计 `IfExp` |
| `test_plain_if_control` | `if flag: return 1` | 1 + 1 = 2 / 2 | 1 + 1 = 2 / 2 | 普通 `if` 两边都计 1，作为对照 |

运行结果：

```text
.\.venv\Scripts\python.exe -m pytest -q tests/test_complexity.py
4 passed

.\.venv\Scripts\python.exe -m pytest -q
61 passed

.\.venv\Scripts\python.exe -m ruff check tests/test_complexity.py
All checks passed!
```

起始基线为 `57 passed`；加入本任务的 4 项测试后为 `61 passed`，无原有测试回归。

## 4. 数据来源：已有记录与本机复跑

- **已有记录**：起始提交中的 `results/benchmark.json` 记录 Requests 有 29 个差异、Flask 有 29 个、Click 有 54 个，共 112 个。其中三个目标行分别是 `['__init__.py', 58, 'check_compatibility', 5, 10]`、`['json/tag.py', 140, 'to_json', 1, 2]`、`['shell_completion.py', 375, 'format_completion', 1, 2]`（最后两个值是本项目 / Radon）。
- **本机复跑**：按任务书第 2.4 节的命令执行了 `benchmark.prepare` 和 `benchmark.compare`，把固定版本的 `.py` 下载到被忽略的 `.local` 目录，仅打印三个目标函数的对照行，没有运行会写回 `results/benchmark.json` 的入口。本次输出为：

```text
requests [['__init__.py', 58, 'check_compatibility', 5, 10]]
flask [['json/tag.py', 140, 'to_json', 1, 2]]
click [['shell_completion.py', 375, 'format_completion', 1, 2]]
```

- 复跑使用的固定提交为 Requests `0e322af87745eff34caffe4df68456ebc20d9068`、Flask `ab8149664182b662453a563161aa89013c806dc9`、Click `934813e4d421071a1b3db3973c02fe2721359a6e`。复跑结果与已有记录一致，说明表中的三组数值可以在本机重现。
- **本机新测**：第 3 节的四个最小样例、第 1 节所述的 Radon `ComplexityVisitor` 行为核对，以及第 2 节中的 AST 节点计数，均为本次在 Python 3.11.18 / Radon 6.0.1 上实测或读取源码核对得到。

## 5. 结论与是否调整算法

三个案例都能解释：Requests 的差值 5 来自 5 个 `assert`；Flask 的差值 1 来自 1 个列表推导式生成器；Click 的差值 1 来自 1 个三元条件表达式。本项目的 `R006` 复杂度是简化的控制流计数，不是 Radon 圈复杂度的完整复刻；两种口径不同本身不代表计算错误，报告和实验对比时必须明确说明。

- **Requests**　保留原有计数规则以便与既有数据对照。Python 的 `-O` 会影响断言的运行时执行。本次集成复核在 Python 3.11.4 和 Radon 6.0.1 上分别用普通模式及 `python -O` 解析相同源码，两次均观察到 5 个 `ast.Assert` 节点，本项目与 Radon 默认值均分别为 5 和 10。仅将 Radon 参数改为 `no_assert=True` 时，两次 Radon 结果才都变为 5。
- **Flask**：本轮不建议调整推导式计数。虽然 Radon 把每个推导式生成器及过滤条件都算作决策点，本项目当前把推导式视为表达式；若改为计入，会普遍影响含推导式的函数，而不是只影响这一处。
- **Click**：本轮也不调整，但三元表达式确实会产生两个取值路径，是三者中最值得在后续统一口径时优先评估的结构。若组长决定改成 Radon 风格，需要明确规则并重跑全组基准，不能只改一个案例。

以上任何对 `rules/structure.py` 的改动都不属于本次 `feat/metrics` 的修改范围：它会改变全组 `results/benchmark.json` 中的 `mean_cc`、`max_cc`、`radon_differences` 和 `R006` 报警数量（默认阈值 10、严格大于才报警），也会影响实验评分，应由组长在统一口径后重新生成并核对。本次只提交 `tests/test_complexity.py` 和 `docs/C.md`，现有算法保持不变。
