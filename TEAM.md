# 小组协作与最终验收

四个分支从 d6797be 开发，已按保留原提交历史的方式合入 main。整合后的程序版本为 [8b833a8](https://github.com/tobeop/PyCodeInspector/commit/8b833a819b4910644dbd4a9c4eb9253b2a16eb7d)，后续提交同步实验数据、演示报告和论文。在仓库中按 A、B、C、D 记录分工，含学号及班级的封面只用于本地交付。

| 分工 | 分支及贡献 | 合入记录 |
|---|---|---|
| A 组长 | feat/scan · 扫描、缓存、评分、网页、实验及集成，[实验记录](docs/A.md) | [6079137](https://github.com/tobeop/PyCodeInspector/commit/6079137b80c757524cef0bf149fca631497c9f37) |
| B | feat/names · 名称与导入解析、作用域测试，[验证记录](docs/B.md) | [PR #2](https://github.com/tobeop/PyCodeInspector/pull/2) · [eef739e](https://github.com/tobeop/PyCodeInspector/commit/eef739ef7d8ef081b06b4b8f744c3510c49b5578) |
| C | feat/metrics · 复杂度对照、三个真实函数及四个测试，[差异分析](docs/C.md) | [PR #1](https://github.com/tobeop/PyCodeInspector/pull/1) · [ac41080](https://github.com/tobeop/PyCodeInspector/commit/ac4108060af632344d2c30054fe6adecd7143195) |
| D | feat/report · HTML 文件与级别筛选、空结果、转义测试，[报告说明](docs/D.md) | [PR #3](https://github.com/tobeop/PyCodeInspector/pull/3) · [ce738ac](https://github.com/tobeop/PyCodeInspector/commit/ce738ac30ec3fb6c82ca5c1b574efe5948328f90) |

B 的首次提交 4587fcf 新增 6 个测试。复核补丁 276535f 修正了跨类名称查找，另加 4 个回归测试，并与共享 AST 接口兼容。C 的两处文档说明已在整合后修订，没有改动复杂度算法。D 分支独立运行的演示分数 20.32 为逐条计权值。整合后沿用 A 的结构计权，分数为 24.17，仍保留原始 8 条问题。

## 验收数据

- [集成检查](results/integration.json)记录了各测试文件的用例数、优化模式复核结果和浏览器筛选计数。A 的 94 项加上 B 的 10 项、C 的 4 项和 D 的 3 项，共 111 项。原环境及新建的离线虚拟环境均全部通过。
- [定向样例](results/cases.json)共 36 例。样例 33 的解包赋值漏报、样例 34 的动态读名误报仍在。它们与自动化功能测试分开统计。
- [包级对照](results/benchmark.json)覆盖 Requests、Flask 和 Click 三个包的 58 个文件。源码包以外的测试和文档不计入该组。
- [范围及计时](results/experiments.json)覆盖 189 个 Python 文件和 12 次范围验证。七轮性能对照显示首次扫描耗时中位数缩短 26.49%，复扫中位数为 0.041 秒。
- [演示报告](results/demo/report.html)须下载后用浏览器打开。最终复核通过禁用外部资源的本机 HTTP 页面完成，12 种文件与级别组合的可见明细、计数和零结果提示符合预期。两套环境导出的 HTML、CSV 与 JSON 分别逐字节一致。

复跑命令见 [README](README.md)。复现七轮性能比较需要可读取提交 7323b8e 的 Git 仓库。测试结果和各次实际计时可按提交历史追溯。原始贡献记录和 Codex 辅助修订记录均已保留。
