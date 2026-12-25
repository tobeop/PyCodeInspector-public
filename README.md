# PyCodeInspector

基于 Python 抽象语法树的源代码质量检测与可视化分析系统。课程协作起始版，供小组复核、开发和测试。

**先看效果**　打开 [演示报告](results/demo/report.html)。在线浏览仓库时请先下载 HTML 再用浏览器打开。故意设置的 8 个问题分别对应 8 条规则。

**一起开发**　阅读 [四人协作指南](TEAM.md)，在个人分支实现自己的改进。实验数据与局限见 [报告草稿](docs/course-report.md)。

## 在 Windows 上运行

安装有 Python 3.11 的电脑可双击 `start.cmd`。第一次会在项目内创建虚拟环境并下载依赖。终端出现网址后访问 http://127.0.0.1:8501 ，用 Ctrl+C 停止。已在运行时直接打开网址即可。修改网页代码后请重启服务。

左侧输入本机源码目录或单个 .py 文件的路径，设置检查项并点击「开始分析」。打开「问题详情」选中一行查看出处，在「函数指标」查看图表和排序，在「报告导出」下载 HTML、CSV 或 JSON。默认载入 examples。网页只监听本机，读取运行程序的电脑上的文件。请勿把这个可读取本地路径的服务开放到公网。

**选择扫描范围**　默认包含 `tests` 和 `docs`。左侧可分别勾选「排除 tests」「排除 docs」，点击「开始分析」后生效。只匹配完整子目录名，忽略大小写，保留 `tests_extra` 和 `docs.py`。直接选中的文件或起始目录照常分析。网页列出实际跳过的目录，JSON 中的 `config.exclude_dirs` 和 `excluded_dirs` 分别记录所选条件和实际跳过的相对路径。示例目录没有这两类子目录，可用项目根目录体验筛选。

也可以在项目根目录用 PowerShell 执行以下命令。以下命令假设已经运行过启动脚本。

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py examples -o reports/demo
.\.venv\Scripts\python.exe main.py . --exclude-tests --exclude-docs -o reports/filtered
.\.venv\Scripts\python.exe benchmark.py
```

命令行导出会覆盖目标目录的 report.html、report.json、report.csv。没有成功解析的文件或出现解析失败时退出码为 1，详情写入报告。HTML 和 JSON 含少量源码片段，分享前请先检查。benchmark.py 下载三个固定版本到 .local，检查压缩包内记录的 Git 提交号，仅提取包内 .py 文件。再次运行会更新 results/benchmark.json，包括本机耗时。

可单独使用任一排除参数。复现实验请参阅 [扫描范围对照记录](docs/A.md)。

## 模块与规则

| 目录 | 作用 |
|---|---|
| core | 文件扫描、AST 解析、参数及检测结果 |
| rules/names.py | R001 未读取的简单局部赋值、R002 未引用导入，结合符号表和 AST |
| rules/structure.py | R003 至 R006，默认超过 50 行、5 个具名参数、4 层或 10 点复杂度时报警 |
| rules/defects.py | R007 可变默认参数、R008 同一语句块中的不可达代码 |
| analysis、visualization | 实验评分与导出 |
| tests、examples | 自动化验证和演示用例 |

检测器不执行被分析的程序。遇到动态导入、运行时反射、作用域遮蔽、复杂控制流时仍可能误报或漏报。不要照单删除代码。Ruff 和 Radon 只在对照实验中使用。

测试环境为 Windows、Python 3.11.4，依赖见 requirements.txt。未指定项目对外发布的许可证，小组应在公开发布前共同确定。
