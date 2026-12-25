# 组长模块 · 项目扫描范围与验证

## 设计

分析项目根目录时，单元测试和文档示例可能改变告警数量、行数和评分。网页与命令行共用 `Config.exclude_dirs`，默认空元组，原有虚拟环境与构建目录排除规则保持不变。只在用户主动选择后额外排除 `tests` 或 `docs`。

`core/scanner.py` 按目录名完整匹配，忽略大小写。在自顶向下遍历中原地更新 `dirs[:]`，让后续遍历不进入被排除的目录。因此这些子目录内的文件不会进入读取、语法解析、进度计算或评分。单个文件和起始目录由用户明确指定，优先于排除选项。

网页用上次实际分析的参数显示结果。切换选项但未点击「开始分析」时，页面提示旧结果仍在显示。若所有文件都被排除，页面提示重新选择范围，不显示满分。JSON 记录所选目录名和实际跳过的相对路径。跳过数量是目录个数，不能直接解读为文件个数。

## 验证

在 Windows、Python 3.11.4 上运行 `python -m pytest -q tests/test_scan.py tests/test_web.py`。测试覆盖四种组合、嵌套目录、相似名称、大小写、单文件、指定起点、排除损坏文件、CLI 三种导出以及网页重新分析。测试目录中默认解析 7 个文件，仅排除 tests 时为 5 个，仅排除 docs 时为 6 个，同时排除时为 4 个。

下表使用 [原实验的固定提交](../results/benchmark.json)，本次从各仓库根目录提取所有 .py 文件并以同样的目录结构扫描。每次同时核对文件、函数、问题和解析失败清单，确认与从默认结果中按完整目录名筛选得到的清单一致。12 次扫描均无解析失败。

| 项目 | 默认文件数 | 排除 tests | 排除 docs | 两者都排除 | 默认 → 两者都排除的报警数 |
|---|---:|---:|---:|---:|---:|
| Requests v2.32.3 | 36 | 21 | 34 | 19 | 106 → 100 |
| Flask 3.1.0 | 83 | 35 | 82 | 34 | 56 → 41 |
| Click 8.1.8 | 70 | 41 | 69 | 40 | 75 → 68 |
| 合计 | 189 | 97 | 185 | 93 | 237 → 209 |

Flask 同时排除了根目录下的 tests 和 docs，以及 examples/javascript/tests、examples/tutorial/tests。报警数减少来自样本变化，不能据此认定代码质量提升。两个排除项都开启后仍包含示例和其他脚本，因此不能与论文中仅扫描 src 下同名包的 58 个文件混用。按原来的包目录复跑，对照结果除耗时外与保存的数据一致。

## 复现方式

在项目根目录开 PowerShell，把下方路径改成对应版本的仓库根目录。每种模式使用不同的输出目录，便于核对 report.json 的 files、errors、issues 和 excluded_dirs。

```powershell
$target = 'D:\Codex\PyCodeInspector\.local\scan-samples\flask'
.\.venv\Scripts\python.exe main.py $target -o reports/all
.\.venv\Scripts\python.exe main.py $target --exclude-tests -o reports/no-tests
.\.venv\Scripts\python.exe main.py $target --exclude-docs -o reports/no-docs
.\.venv\Scripts\python.exe main.py $target --exclude-tests --exclude-docs -o reports/filtered
```

上面的示例路径是组长电脑的本地缓存，未纳入仓库。其他成员可使用 [Flask 3.1.0 对应源码](https://github.com/pallets/flask/tree/ab8149664182b662453a563161aa89013c806dc9) 解压后的根目录。
