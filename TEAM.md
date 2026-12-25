# 小组协作与集成验收

[私有仓库](https://github.com/tobeop/PyCodeInspector)已建好。组长阶段的成果位于 `feat/scan`，`main` 保留起始版。组员接受仓库邀请后，用本人账号和本人 Git 作者信息提交实际工作。账号和学号不写入项目源码或实验数据。

## 四人分工

| 角色与分支 | 负责文件 | 交付与核对 |
|---|---|---|
| A 组长 · feat/scan | core、analysis、网页、实验与论文 | 已完成独立开发与验证，待组员交付后复测 |
| B · feat/names | rules/names.py、tests/test_scope.py、docs/B.md | 验证本地导入仅用于字符串注解、作用域遮蔽和带类型标注的公开导出，记录修改前后行号 |
| C · feat/metrics | tests/test_complexity.py、docs/C.md | 对照三个实际函数和四个最小样例。第一轮保留复杂度口径，若建议调整，先说明对实验数据的影响 |
| D · feat/report | visualization/report.py、tests/test_report.py、docs/D.md | 离线 HTML 增加文件和级别筛选。验证交集、清空、无命中及转义，保留截图 |

### 接口与预期

- B 的名称分析仍接收 tree、source、report、filename。组长分支增加可选的 nodes 关键字以共享节点序列，合并时保留该参数。另可复核 [定向案例](results/cases.json) 33 与 34，分别涉及元组解包和动态取名。不要为通过案例而改动预期标签。
- C 的对照数据以文件、定义行和函数名匹配。Requests 的 __init__.py 第 58 行、Flask 的 json/tag.py 第 140 行、Click 的 shell_completion.py 第 375 行可作为核查入口。
- D 只改离线 HTML 的交互，保留 exports(data) 的 html、csv、json 三个字节输出，以及自动转义。与组长分支汇合时注意保留新的评分与扫描范围说明。演示样例从全部、仅 orders.py、仅警告、orders.py 且警告、orders.py 且高风险、levels.py 且高风险、恢复全部依次应显示 8、6、4、2、1、0、8 条。
- 同一份报告中的截图、测试总数、评分和实验结果由组长统一更新。任务分配不代表个人实际贡献，最终按提交、评审和实测填写分工。

## 组员操作

首次使用时先接受邀请。以下以 B 为例，其他成员换成自己的分支和文件。若已有本地仓库，不重复克隆。先确认工作区干净，再从团队约定的 main 起点创建分支。

```powershell
git clone https://github.com/tobeop/PyCodeInspector.git
Set-Location -LiteralPath PyCodeInspector
git switch main
git pull --ff-only origin main
git switch -c feat/names
.\start.cmd
```

首次启动完成安装后，可在项目目录另开 PowerShell 运行测试。起始 main 和组长分支的测试数量不同，按所用版本记录。提交前检查暂存区，只包含自己负责的改动。

```powershell
.\.venv\Scripts\python.exe -m pytest -q
git status --short
git add rules/names.py tests/test_scope.py docs/B.md
git diff --cached
git commit -m "说明实际处理的名称检测问题和测试"
git push -u origin feat/names
```

推送后向 main 发起 Pull Request，写清复现步骤、实际改动、测试结果与局限。由组长检查，未经确认不自行合并，不强推。其他成员同步已合并内容时先保存手头改动，再在个人分支执行 git fetch origin 和 git merge origin/main。参考 [GitHub Flow](https://docs.github.com/zh/get-started/using-github/github-flow)。

## 组长收齐提交后复核

1. 核对每个 PR 的提交者、文件范围和成员说明。检查各分支是否与共享 AST 遍历、评分结构兼容。
2. 在单独的集成工作区运行全套测试、演示、validation.py 和真实项目对照。复核每个数值变化，尤其是名称检查与圈复杂度的差异。如果组员改变检测行为，不能继续把新告警集与 7323b8e 视作完全等价。
3. 对照离线 HTML、JSON 和 CSV 的总数，核查 ZIP 可以启动。按实测更新报告，确认成员姓名、学号、班级和实际分工。填写个人信息的版本留在仓库外。
4. 课程要求每组提交一份电子版和一份纸质版。确认助教邮箱、纸质版交付地点及具体截止时间后，在元旦前由组长统一提交。若助教需要访问私有代码仓库，先确认接收账号或允许的源码提交方式。
