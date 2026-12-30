# 组员 D · 离线 HTML 报告筛选

## 1. 功能实现

- 在报告的“问题明细”区域增加文件和级别下拉框，默认均为“全部”。
- 使用 `data-file` 和 `data-severity` 保存每条问题的筛选属性。内嵌 JavaScript 监听下拉框的变化，以逻辑与组合两个筛选条件，通过 `hidden` 属性控制明细是否显示。
- 动态更新“显示 X / 共 Y 条”，零结果时显示“无命中记录。”，切换回全部后恢复所有明细。
- 保留原有的源码展开、修改建议、Jinja2 自动转义、课程评分说明以及 HTML、CSV、JSON 导出接口。所有筛选操作均在浏览器本地完成。

## 2. 演示项目验证

基础分支为 `main`，起始提交为 `d6797be`，开发分支为 `feat/report`。使用 Windows、Python 3.11.4 和任务书指定依赖，在修改前后分别生成报告。

```powershell
.\.venv\Scripts\python.exe main.py examples -o reports/before
.\.venv\Scripts\python.exe main.py examples -o reports/after
```

两份报告均成功解析 2 个文件、发现 8 条问题，课程实验评分均为 20.32。

| 文件 | 级别 | 预期条数 | 实测条数 |
| --- | --- | ---: | ---: |
| 全部 | 全部 | 8 | 8 |
| orders.py | 全部 | 6 | 6 |
| 全部 | 警告 | 4 | 4 |
| orders.py | 警告 | 2 | 2 |
| orders.py | 高风险 | 1 | 1 |
| levels.py | 高风险 | 0 | 0 |
| 全部 | 全部 | 8 | 8 |

使用 Chrome 158.0.8127.108 通过 Playwright 在离线浏览器上下文中直接打开本地 HTML 文件，逐一选择上述七组条件，确认明细可见数量和计数一致。筛选为 `orders.py` + `警告` 时展开明细，源码和修改建议可见。筛选为 `levels.py` + `高风险` 时显示零结果提示，切回全部后恢复 8 条记录。页面无 JavaScript 错误，浏览器无外部资源请求。前后两份 CSV 和 JSON 文件的 SHA-256 哈希分别一致。

验证截图保存在本地 `reports/筛选成功.png` 和 `reports/零结果.png`，另行提供给组长。

## 3. 自动化测试

新增 `tests/test_report.py`，覆盖空目录、中文文件名、包含特殊字符的文件名以及源码中 `<script>` 字样的 HTML 转义。

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_report.py
.\.venv\Scripts\python.exe -m pytest -q
```

| 测试范围 | 结果 |
| --- | --- |
| 修改前全量测试 | 57 passed |
| 新增报告测试 | 3 passed |
| 修改后全量测试 | 60 passed |
