import csv
import io
import json
from collections import Counter

from jinja2 import Environment

from core.models import RULES


def safe_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def exports(data):
    buf = io.StringIO(newline="")
    writer = csv.writer(buf)
    writer.writerow(["文件", "行号", "编号", "问题", "级别", "说明", "建议"])
    for i in data["issues"]:
        writer.writerow(
            [
                safe_cell(i[k])
                for k in (
                    "file",
                    "line",
                    "rule",
                    "title",
                    "severity",
                    "detail",
                    "advice",
                )
            ]
        )
    template = Environment(autoescape=True).from_string(PAGE)
    counts = Counter(i["rule"] for i in data["issues"])
    html = template.render(
        d=data,
        counts=counts,
        rules=RULES,
        peak=max(counts.values(), default=1),
        top=sorted(data["functions"], key=lambda f: -f["complexity"])[:10],
    )
    return {
        "html": html.encode(),
        "csv": buf.getvalue().encode("utf-8-sig"),
        "json": json.dumps(data, ensure_ascii=False, indent=2).encode(),
    }


PAGE = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ d.project }} · PyCodeInspector</title>
<style>
body{max-width:1050px;margin:40px auto;padding:0 4%;background:#f6f8fc;color:#192e43;font:15px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}
header{background:#102e43;color:#fff;padding:30px;border-radius:16px}
small,summary{color:#08766e}header small{color:#8aedce;letter-spacing:2px}h1{margin:5px 0 12px}
section,details{padding:16px 22px;background:white;border:1px solid #dde4ea;border-radius:12px;margin:10px 0;overflow:auto}
h2{margin:30px 0 10px}summary{cursor:pointer;font-weight:600}pre{background:#12293c;color:#effdfa;padding:16px;overflow:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}
.bar{height:8px;border-radius:6px;background:#10a38c;margin-bottom:10px}
b{float:right}span{color:#ba5027}table{border-collapse:collapse;width:100%}td,th{padding:5px;border-bottom:1px solid #ddd;text-align:left}
.filters{display:flex;flex-wrap:wrap;align-items:center;gap:12px 24px}
.filters select{max-width:100%;padding:6px 10px;border:1px solid #dde4ea;border-radius:6px;background:white;color:inherit;font:inherit}
[hidden]{display:none!important}
@media print{details{break-inside:avoid}body{margin:0}}
</style>
<header><small>PYCODEINSPECTOR &nbsp; / &nbsp; 静态分析报告</small><h1>{{ d.project }}</h1>
{{ d.files|length }} 个解析成功的文件　{{ d.lines }} 行有效代码　{{ d.functions|length }} 个函数　{{ d.classes }} 个类　{{ d.issues|length }} 条提示及警告
<br>课程实验评分　{{ d.score if d.score is not none else '无可用评分' }}{% if d.lines<100 %}　小样本，分数易波动{% endif %}</header>
{% if d.errors %}<section><span>未计入统计的文件 {{ d.errors|length }} 个</span>{% for e in d.errors %}<div>{{e.file}} · {{e.error}}</div>{% endfor %}</section>{% endif %}
<div class="grid"><div><h2>各规则命中数</h2><section>
{% for k in d.config.enabled %}{{ k }}　{{ rules[k][0] }}<b>{{counts[k]}}</b>
<div class="bar" style="width:{{counts[k]*100/peak}}%"></div>{% endfor %}</section></div>
<div><h2>复杂度最高的函数</h2><section><table><tr><th>函数</th><th>行数</th><th>深度</th><th>复杂度</th></tr>
{% for f in top %}<tr><td title="{{f.file}}:{{f.line}}">{{ f.name }}</td><td>{{f.length}}</td><td>{{f.depth}}</td><td>{{f.complexity}}</td></tr>{% endfor %}</table></section></div></div>
<h2>问题明细</h2><p>展开查看源码和修改建议。检测结果需人工复核。</p>
<section class="filters">
<label for="file-filter">文件</label><select id="file-filter">
<option value="">全部</option>
{% for f in d.files|sort(attribute='file', case_sensitive=true) %}<option value="{{f.file}}">{{f.file}}</option>{% endfor %}
</select>
<label for="severity-filter">级别</label><select id="severity-filter">
<option value="">全部</option>
{% for level in ('提示', '警告', '高风险') %}<option value="{{level}}">{{level}}</option>{% endfor %}
</select>
<output id="issue-count" aria-live="polite">显示 {{d.issues|length}} / 共 {{d.issues|length}} 条</output>
</section>
<div id="issue-list">
{% for i in d.issues %}<details data-file="{{i.file}}" data-severity="{{i.severity}}"><summary>{{ i.file }}:{{i.line}}　{{i.rule}} · {{i.title}}　<span>{{i.severity}}</span></summary>
<p>{{i.detail}}</p><pre>{{i.snippet}}</pre>{{i.advice}}</details>{% endfor %}
</div>
<p id="empty-results"{% if d.issues %} hidden{% endif %}>无命中记录。</p>
<script type="text/javascript">
const fileFilter = document.getElementById('file-filter');
const severityFilter = document.getElementById('severity-filter');
const issues = document.querySelectorAll('#issue-list details');
const count = document.getElementById('issue-count');
const empty = document.getElementById('empty-results');

function filterIssues() {
    let visible = 0;
    for (const issue of issues) {
        const matchesFile = !fileFilter.value || issue.dataset.file === fileFilter.value;
        const matchesSeverity = !severityFilter.value || issue.dataset.severity === severityFilter.value;
        issue.hidden = !(matchesFile && matchesSeverity);
        if (!issue.hidden) visible++;
    }
    count.textContent = `显示 ${visible} / 共 ${issues.length} 条`;
    empty.hidden = visible !== 0;
}

fileFilter.addEventListener('change', filterIssues);
severityFilter.addEventListener('change', filterIssues);
filterIssues();
</script>
<h2>检测条件</h2><section>函数行数 {{d.config.length}}　参数 {{d.config.params}}　嵌套 {{d.config.depth}}　复杂度 {{d.config.complexity}}，超过阈值时提示。
<br>排除子目录名：{{d.config.exclude_dirs|join('、') or '未额外排除'}}。实际跳过 {{d.excluded_dirs|length}} 个目录。
<br>按每千行加权问题数 D 计算 100 / (1 + D / 100)。提示、警告、高风险的权重依次为 1、3、5。
{% if d.scoring and d.score is not none %}
<br>同一函数的结构问题只计最高权重，所有问题均保留。原始权重 {{d.scoring.raw_weight}}，合并减去 {{d.scoring.overlap}}，计入 {{d.scoring.weight}}，D 为 {{d.scoring.density}}。
<br>逐条计权得 {{d.scoring.original_score}} 分，合并后得 {{d.score}} 分。{% if d.scoring.partial %}部分内容未能读取，评分只覆盖已解析文件。{% endif %}
{% endif %}仅比较检测条件相同的项目。</section></html>"""
