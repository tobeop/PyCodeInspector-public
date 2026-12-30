# 小组协作与最终验收

四个分支均从 dc012d4 开始开发，合入 main 时保留了各自的提交记录。整合后的程序版本为 [b1a0b6b](https://github.com/tobeop/PyCodeInspector-public/commit/b1a0b6bbb7604236b1f96397ef71096fa867d281)，后续提交同步实验数据、演示报告和论文。在仓库中按 A、B、C、D 记录分工，含学号及班级的封面只用于本地交付。

| 分工与 GitHub 用户名 | 分支及贡献 | 工作提交与合并记录 |
|---|---|---|
| A 组长 · `tobeop` | feat/scan · 扫描、缓存、评分、网页、实验及集成，[实验记录](docs/A.md) | [6d106d9](https://github.com/tobeop/PyCodeInspector-public/commit/6d106d98b6eb736cd8cc593a055c285f10aecf5e) · [合并](https://github.com/tobeop/PyCodeInspector-public/commit/6d9debcf6c5bbac5fe23f044628b7efb3989f60a) |
| B · `duwanleyilai` | feat/names · 名称与导入解析、作用域测试，[验证记录](docs/B.md) | [35a6bd1](https://github.com/tobeop/PyCodeInspector-public/commit/35a6bd1ebb06ce1de465a1a0d5b23770e00c33ee) · [合并](https://github.com/tobeop/PyCodeInspector-public/commit/7b3fb5a77e33e32faa8bf4f71d6f8bef4a47dc05) |
| C · `12300d` | feat/metrics · 复杂度对照、三个真实函数及四个测试，[差异分析](docs/C.md) | [b0c211d](https://github.com/tobeop/PyCodeInspector-public/commit/b0c211dfff6204dc4648d4b519e49715417526a7) · [合并](https://github.com/tobeop/PyCodeInspector-public/commit/98d470112442f14d393d0ef7ab5a5fff3ec3e736) |
| D · `lishiminnb543-netizen` | feat/report · HTML 文件与级别筛选、空结果、转义测试，[报告说明](docs/D.md) | [b685db1](https://github.com/tobeop/PyCodeInspector-public/commit/b685db1de4f7a23256e744758b34a29328a7a4c6) · [合并](https://github.com/tobeop/PyCodeInspector-public/commit/849196f93110ed21c2bc0ce30a902c88474ef40f) |

组长使用 Codex 辅助编程、测试和整理文稿。公开版将组长负责的 19 条记录的 Git 作者字段从 `Codex` 改为 `tobeop`，提交者字段仍为 `Codex`。三位组员的署名、提交内容、提交时间均未改动。原仓库的 PR 讨论未迁移，表中的“合并”链接指向本仓库的合并提交。

B 的首次提交 35a6bd1 新增 6 个测试。复核补丁 2f49965 修正了跨类名称查找，另加 4 个回归测试，并与共享 AST 接口兼容。C 的两处文档说明已在整合后修订，没有改动复杂度算法。D 分支独立运行的演示分数 20.32 为逐条计权值。整合后沿用 A 的结构计权，分数为 24.17，仍保留原始 8 条问题。

## 验收数据

- [集成检查](results/integration.json)记录了各测试文件的用例数、优化模式复核结果和浏览器筛选计数。A 的 94 项加上 B 的 10 项、C 的 4 项和 D 的 3 项，共 111 项。原环境及新建的离线虚拟环境均全部通过。
- [定向样例](results/cases.json)共 36 例。样例 33 的解包赋值漏报、样例 34 的动态读名误报仍在。它们与自动化功能测试分开统计。
- [包级对照](results/benchmark.json)覆盖 Requests、Flask 和 Click 三个包的 58 个文件。源码包以外的测试和文档不计入该组。
- [范围及计时](results/experiments.json)覆盖 189 个 Python 文件和 12 次范围验证。七轮性能对照显示首次扫描耗时中位数缩短 26.49%，复扫中位数为 0.041 秒。
- [演示报告](results/demo/report.html)须下载后用浏览器打开。最终复核通过禁用外部资源的本机 HTTP 页面完成，12 种文件与级别组合的可见明细、计数和零结果提示符合预期。两套环境导出的 HTML、CSV 与 JSON 分别逐字节一致。

复跑命令见 [README](README.md)。复现七轮性能比较需要可读取提交 51eeb68 的 Git 仓库。测试结果和各次实际计时可按提交历史追溯。原始贡献记录和 Codex 辅助修订记录均已保留。
