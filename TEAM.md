# 四个人如何同时开发

这份起始代码由 Codex 辅助生成，已经包含八条基础规则。以下是建议认领的新任务，尚未代任何组员完成或提交。每人用自己的账号和 Git 作者信息，保留真实的开发、复现和评审记录。请按课程对 AI 辅助的要求说明使用情况。

## 第一轮先分四个互不依赖的任务

| 负责人 | 分支 | 修改范围与目标 | 独立验收 |
|---|---|---|---|
| 组长 A | feat/scan | core/scanner.py、tests/test_scan.py。支持按项目选择是否排除 tests 和 docs，默认行为保持一致。负责最终合并和实验复跑 | 构造 src、tests、docs 和名字相近的 tests_extra，验证两种模式下的文件集合 |
| B | feat/names | rules/names.py、tests/test_scope.py。处理函数内导入仅用于字符串注解、导入重名遮蔽、带类型标注的 __all__ | 用三个独立样例先验证当前行为，再补正反例，对照 Ruff 解释差异 |
| C | feat/metrics | rules/structure.py、tests/test_complexity.py。研究 assert、条件表达式与推导式的计数，给出保留或更改当前口径的依据 | 复核 Requests 的 check_compatibility，再从 Flask 和 Click 各选一个差异函数，记录手算值和两工具结果 |
| D | feat/report | visualization/report.py、tests/test_report.py。给离线 HTML 增加按级别和文件筛选，并显示筛选后数量 | 离线打开报告，测试空结果、中文文件名和含尖括号的源码，确认导出内容转义正常 |

组长先协调参数接口。第一轮各人只改上表中的文件，公共入口、网页接线与最终 results 由组长统一调整。不要让所有人同时保存同一个实验结果文件。每个成员的实验说明分别写入 docs/A.md、B.md、C.md、D.md，组长按实际情况合并进课程报告。

## 组长只做一次

1. 在 GitHub 建一个空仓库 PyCodeInspector。建议先选私有，避免作业在提交前公开。不要在线初始化 README，保留本地共同起点。
2. 在本地仓库执行下方命令，把 OWNER 替换为组长的 GitHub 用户名。先检查即将推送的提交和文件。若已有远程地址或远端非空，先核实，不要强推。
3. 在仓库 Settings → Collaborators 邀请另三人的 GitHub 账号，等对方接受。把同一个仓库链接和对应分支名发给大家。

```powershell
Set-Location -LiteralPath 'D:\Codex\PyCodeInspector'
git status
git log -1 --stat
git remote add origin https://github.com/OWNER/PyCodeInspector.git
git push -u origin main
git switch -c feat/scan
```

## 组员分别操作

以 B 为例。C、D 替换分支和文件。每人克隆一次，切勿把压缩包解压后各自建立不相干的仓库。

```powershell
git clone https://github.com/OWNER/PyCodeInspector.git
Set-Location -LiteralPath PyCodeInspector
git switch -c feat/names
.\start.cmd
```

首次安装后可按 Ctrl+C 停止服务，或在同目录另开 PowerShell。写出能复现问题的测试，用自己的代码修复，运行全套测试，再检查并提交。

```powershell
.\.venv\Scripts\python.exe -m pytest -q
git status
git add rules/names.py tests/test_scope.py
git diff --cached
git commit -m "处理函数内仅用于注解的导入并补充作用域测试"
git push -u origin feat/names
```

提交说明要和实际工作一致。推送分支后，在 GitHub 新建 Pull Request，目标分支选 main，写清复现样例、修改原因、前后结果。请另一位组员检查，测试通过后由组长合并，建议保留实际提交历史。

## 同步其他人的改动

GitHub 不会自动同步每次键盘修改。改动提交并推送后别人才能拉取。先提交或暂存本地未完成的工作，在自己的功能分支运行以下命令。

```powershell
git fetch origin
git merge origin/main
.\.venv\Scripts\python.exe -m pytest -q
git push
```

出现冲突先与原作者核对，解决后再提交。新任务从更新后的 main 新建分支。最终由组长在合并后的 main 复跑测试与实验，核对姓名、学号、分工、仓库链接和纸质版。电子版和纸质版各组只交一份。

若最终决定个人完成，请向老师确认分组名单能否调整，并按实际贡献填写。不要用他人的账号代交代码。

参考 [GitHub Flow 官方说明](https://docs.github.com/zh/get-started/using-github/github-flow)。
