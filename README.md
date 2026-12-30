# PyCodeInspector

在本机检查 Python 文件或目录，按规则定位源码，查看函数结构、评分依据并导出报告。核心使用 Python 标准库 `ast`、`symtable` 和 `tokenize`，分析过程中不导入或执行被测程序。

[课程报告 PDF](docs/PyCodeInspector.pdf) · [可编辑 Word](docs/PyCodeInspector.docx) · [报告正文](docs/course-report.md) · [组长实验记录](docs/A.md) · [协作与验收](TEAM.md)

![示例扫描结果，两个文件命中八条规则](docs/figures/overview.jpg)

## 启动与演示

在 Windows x64 上安装 Python 3.11 并确保 `py -3.11 --version` 可用。双击 `start.cmd`，看到网址后打开 [本机网页](http://127.0.0.1:8501)。首次启动会在项目目录创建 .venv。源码包默认联网安装，带有 .local/wheels 的离线包会从本机安装。网页仅监听 127.0.0.1，按 Ctrl+C 停止。修改程序后需重新启动。

1. 默认载入 examples。预期为 2 个文件、51 行有效代码、3 个函数和 8 条告警。演示代码故意包含问题。
2. 在「问题详情」将级别切换到「高风险」，查看 orders.py 第 4 行的可变默认参数。勾选表格左边的行选择框可查看其他位置。
3. 在「函数指标」核对 label 的 53 行、嵌套深度 1、圈复杂度 18。多个同级判断不等于多层嵌套。
4. 在「评分与导出」查看逐条计权 20.32 分和按函数合并后的 24.17 分。下载的 HTML、CSV 和 JSON 包含全部问题。HTML 和 JSON 含部分源码，分享前请先检查。
5. 在左侧换成本机路径，点击「开始分析」。再次分析同一份源码时会显示复用数量。切换选项后，重新分析才会更新报告。

可下载并用浏览器打开 [离线演示报告](results/demo/report.html)。在「问题明细」中选择 orders.py 与「警告」应显示 2 条，选择 levels.py 与「高风险」应为 0 条，全部恢复后为 8 条。[CSV 清单](results/demo/report.csv) 和 [JSON 数据](results/demo/report.json) 来自同一次扫描。

## 扫描与评分约定

默认跳过虚拟环境、构建目录、缓存和符号链接等，完整列表见 [扫描器](core/scanner.py)。可额外排除 tests 或 docs，忽略大小写，保留 tests_extra 和 docs.py。用户指定的起始目录或单个文件照常处理。JSON 中的 config.exclude_dirs 表示排除选项，excluded_dirs 记录实际跳过的相对目录。

系统为每条提示、警告、高风险分配 1、3、5 的实验权重。R003 至 R006 同一文件同一函数起始行的结构告警只计最高权重，其他告警逐条计算。设合并后权重为 W，有效行数为 L。每千行权重 D = 1000 × W / L，实验评分为 100 / (1 + D / 100)。无有效行或无启用规则时不评分。部分解析失败时只统计成功文件。分数没有经过行业标定，比较前应核对范围、阈值与启用规则。

| 检查 | 位置 | 默认行为 |
|---|---|---|
| R001、R002 | [名称分析](rules/names.py) | 简单局部变量和导入的引用情况 |
| R003 至 R006 | [结构分析](rules/structure.py) | 超过 50 行、5 个具名参数、4 层嵌套、10 点复杂度时提示 |
| R007、R008 | [缺陷模式](rules/defects.py) | 检查共享可变默认值和部分不可达代码 |

## 运行测试与复现实验

以下 PowerShell 命令在项目根目录执行。若还没有 .venv，请先运行一次启动脚本。命令行输出到指定目录，重复执行会覆盖其中同名报告。部分解析失败或没有成功的文件时，命令行仍写出结果并返回退出码 1。

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py examples -o reports/demo
.\.venv\Scripts\python.exe main.py . --exclude-tests --exclude-docs -o reports/filtered
.\.venv\Scripts\python.exe validation.py
.\.venv\Scripts\python.exe benchmark.py
.\.venv\Scripts\python.exe experiments.py --rounds 7 -o reports/experiments.json
```

| 入口 | 本轮结果与解释 |
|---|---|
| Pytest | 主分支 [111 项自动化测试](results/integration.json) 全部通过，覆盖规则、扫描、评分、复用、网页和离线报告 |
| [validation.py](validation.py) | [36 个定向样例](results/cases.json) 中 1 个误报、1 个漏报。参与调试的样例不能代表实际项目准确率 |
| [benchmark.py](benchmark.py) | [三个源码包](results/benchmark.json) 共 58 个文件、207 条告警。与 Ruff 对照行号，与 Radon 对照函数数值 |
| [experiments.py](experiments.py) | [三仓库范围与性能](results/experiments.json) 共 189 个文件。相对 51eeb68，七轮首次扫描耗时中位数由 1.740 秒降至 1.279 秒 |

validation.py 和 benchmark.py 分别重写 results/cases.json 和 results/benchmark.json。后两个仓库实验首次运行需要联网下载公开源代码，压缩包只用于读取 .py 文件。性能对照另需本仓库的完整 Git 历史和 Git 命令，代码压缩包不包含 .git。离线演示可直接使用已保存的实验结果。

当前版本对解包赋值、动态字典访问和复杂控制流仍有局限。告警需要人工复核。本仓库公开展示课程项目，团队尚未指定对外发布许可证。
