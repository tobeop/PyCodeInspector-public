from collections import Counter
from html import escape
from pathlib import Path
from time import perf_counter

import pandas as pd
import streamlit as st

from core.analyzer import ScanCache, scan
from core.models import RULES, Config
from visualization import charts
from visualization.report import exports

ROOT = Path(__file__).resolve().parent
DEMO = str(ROOT / "examples")
st.set_page_config(page_title="PyCodeInspector · 源码质量报告", layout="wide")
st.html(ROOT / "visualization" / "dashboard.css")


def controls():
    st.html(
        '<div class="brand"><span class="symbol">&lt;/&gt;</span><div><strong>PyCodeInspector</strong><small>Python 静态分析</small></div></div>'
    )
    st.html('<div class="side-title">扫描范围</div>')
    path = st.text_input("源码路径", DEMO, help="输入本机文件夹或单个 .py 文件的路径。")
    a, b = st.columns(2)
    skip_tests = a.checkbox("排除 tests", key="skip_tests")
    skip_docs = b.checkbox("排除 docs", key="skip_docs")
    excluded = tuple(
        name for name, skip in (("tests", skip_tests), ("docs", skip_docs)) if skip
    )
    run = st.button(
        "开始分析", icon=":material/play_arrow:", type="primary", width="stretch"
    )
    st.divider()
    st.html('<div class="side-title">规则阈值</div>')
    a, b = st.columns(2)
    length = a.number_input("函数行数", 1, value=50)
    params = b.number_input("参数数量", 0, value=5)
    depth = a.number_input("嵌套深度", 0, value=4)
    cc = b.number_input("圈复杂度", 1, value=10)
    st.caption("超过设定值时报告问题。")
    with st.expander("选择检测规则"):
        enabled = tuple(
            k for k, v in RULES.items() if st.checkbox(k + " " + v[0], True, key=k)
        )
    st.caption("仅在本机读取源码，不执行被测程序。")
    return (
        path.strip().strip('"'),
        Config(length, params, depth, cc, enabled, excluded),
        run,
    )


def analyze(path, cfg):
    if not cfg.enabled:
        st.error("请至少选择一条检测规则。")
        st.stop()
    bar = st.progress(0, text="正在扫描 Python 文件")
    if "cache" not in st.session_state:
        st.session_state.cache = ScanCache()
    cache = st.session_state.cache
    previous = -1

    def update(value):
        nonlocal previous
        percent = int(value * 100)
        if percent != previous:
            bar.progress(percent, text=f"正在分析源码 · {percent}%")
            previous = percent

    try:
        start = perf_counter()
        report = scan(path, cfg, update, cache=cache)
        st.session_state.elapsed = perf_counter() - start
    except (OSError, ValueError) as exc:
        st.error(f"无法读取源码，请检查路径。{exc}")
        st.stop()
    finally:
        bar.empty()
    st.session_state.data = report
    st.session_state.origin = (path, cfg)
    st.session_state.revision = st.session_state.get("revision", 0) + 1
    for field in ("file_filter", "type_filter", "level_filter"):
        st.session_state.pop(field, None)


def heading(title, note=""):
    st.html(
        f'<div class="summary-line"><div class="panel-title">{escape(title)}</div><span class="panel-sub">{escape(note)}</span></div>'
    )


def summary(d, origin, cfg):
    omitted = d["excluded_dirs"]
    total = len(d["files"])
    text = "部分未解析" if d["errors"] else "扫描完成"
    reuse = st.session_state.cache.reused
    context = "演示样例" if origin == DEMO else "本地扫描"
    scope = f" · 排除 {'、'.join(cfg.exclude_dirs)}" if cfg.exclude_dirs else ""
    st.html(f"""<div class="headline"><div><h1>源码质量报告</h1>
    <div class="location">{context}　/　<strong>{escape(d["project"] or origin)}</strong>　·　{len(cfg.enabled)} 条规则{scope}</div></div>
    <div class="status {"partial" if d["errors"] else ""}">{text}　{st.session_state.elapsed:.3f} 秒{f"　复用 {reuse} 个文件" if reuse else ""}</div></div>""")
    if cfg.exclude_dirs:
        if omitted:
            with st.expander(f"查看跳过的子目录（{len(omitted)}）"):
                st.text("\n".join(omitted))
        else:
            st.caption("本次未遇到符合排除条件的子目录。")
    if d["errors"]:
        with st.expander(
            f"有 {len(d['errors'])} 处未能读取或解析，评分仅覆盖已分析的文件",
            expanded=True,
        ):
            st.dataframe(d["errors"], hide_index=True)
    if not total:
        if omitted and not d["errors"]:
            st.info("当前范围内没有 Python 文件。可取消目录排除后重新分析。")
        else:
            st.info("没有成功解析的 Python 文件。请检查路径或源码版本。")
        st.stop()

    with st.container(key="numbers"):
        cols = st.columns(5)
        with cols[0], st.container(key="score"):
            st.metric(
                "实验评分", f"{d['score']:.2f}" if d["score"] is not None else "—"
            )
        for col, label, value in zip(
            cols[1:],
            ("已分析文件", "有效代码行", "函数数量", "问题数量"),
            (total, d["lines"], len(d["functions"]), len(d["issues"])),
        ):
            col.metric(label, f"{value:,}")
    if d["scoring"]["small_sample"]:
        st.caption(
            ("演示代码故意保留问题。" if origin == DEMO else "")
            + "有效代码不足 100 行，单条问题对评分影响较大。"
        )
    elif not d["lines"]:
        st.caption("没有有效代码行，本次不计算评分。")


def overview(d):
    if not d["issues"]:
        st.success("已分析文件中，当前启用的规则没有命中问题。")
        return
    a, b = st.columns([0.96, 1.04])
    with a, st.container(border=True, key="panel-level"):
        heading("问题级别", "按严重程度")
        charts.severity_donut(d["scoring"]["counts"])
    with b, st.container(border=True, key="panel-type"):
        types = Counter(i["rule"] for i in d["issues"])
        heading("问题类型", f"命中 {len(types)} 类")
        charts.rankings(sorted(types.items(), key=lambda x: (-x[1], x[0])))
    with st.container(border=True, key="panel-file"):
        by_file = Counter(i["file"] for i in d["issues"])
        heading(
            "按文件统计",
            f"共 {len(by_file)} 个文件有记录"
            + ("，显示前 10 个" if len(by_file) > 10 else ""),
        )
        charts.rankings(by_file.most_common(10), files=True)


def details(d):
    if not d["issues"]:
        st.info("无问题记录。")
        return
    selected = pd.DataFrame(d["issues"])
    filters = []
    for col, (label, field, key) in zip(
        st.columns([1.35, 1, 1]),
        [
            ("文件", "file", "file_filter"),
            ("规则", "title", "type_filter"),
            ("级别", "severity", "level_filter"),
        ],
    ):
        options = sorted(selected[field].unique())
        filters.append((field, col.selectbox(label, ["全部"] + options, key=key)))
    for field, value in filters:
        if value != "全部":
            selected = selected[selected[field] == value]
    if selected.empty:
        st.info("没有同时满足以上条件的问题，请更换筛选条件。")
        return
    selected = selected.sort_values(
        "severity",
        key=lambda s: s.map({"高风险": 0, "警告": 1, "提示": 2}),
        kind="stable",
    )
    heading("问题清单", f"共 {len(selected)} 条，点选一行查看源码")
    table = selected[["severity", "file", "line", "rule", "title", "detail"]].copy()
    table.columns = ["级别", "文件", "行号", "编号", "问题类型", "说明"]
    event = st.dataframe(
        table,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        width="stretch",
        height=min(295, 39 + len(table) * 35),
        key=f"rows-{st.session_state.revision}-{filters}",
    )
    row = (event.selection.rows or [0])[0]
    item = selected.iloc[row if row < len(selected) else 0]
    color = charts.SEVERITY[item.severity]
    snippet = "".join(
        f'<div class="{"focus" if line.startswith(">") else ""}">{escape(line)}</div>'
        for line in item.snippet.split("\n")
    )
    with st.container(border=True, key="panel-issue"):
        st.html(f"""<div class="issue-head"><span style="background:{color}16;color:{color}">{item.rule} · {item.severity}</span>
        <strong>{escape(item.file)} · 第 {item.line} 行</strong></div>
        <div>{escape(item.detail)}</div><div class="finding-code">{snippet}</div>
        <div class="recommend"><strong>修改建议</strong>{escape(item.advice)}</div>""")


def metrics(d, cfg):
    if not d["functions"]:
        st.info("未发现函数定义。")
        return
    func = pd.DataFrame(d["functions"])
    st.caption(
        f"{d['classes']} 个类，平均圈复杂度 {func.complexity.mean():.2f}，最大值 {func.complexity.max()}。橙色标出超过阈值 {cfg.complexity} 的函数。"
    )
    charts.function_plots(func, cfg.complexity)
    table = func.sort_values("complexity", ascending=False, kind="stable").rename(
        columns={
            "file": "文件",
            "name": "函数名",
            "line": "行号",
            "length": "长度",
            "parameters": "参数",
            "depth": "深度",
            "complexity": "复杂度",
        }
    )
    st.dataframe(
        table, hide_index=True, width="stretch", height=min(370, 39 + len(table) * 35)
    )


def download(d, cfg):
    score = d["scoring"]
    with st.container(border=True, key="panel-score"):
        heading("评分依据", "分数仅供课程实验参考")
        if d["score"] is not None:
            counts = score["counts"]
            formula = " + ".join(
                f"{counts[k]} × {w}" for k, w in score["weights"].items()
            )
            rows = [
                ("提示、警告、高风险逐条加权", f"{formula} = {score['raw_weight']}"),
                (
                    "同一函数的结构问题只计最高权重",
                    f"{score['raw_weight']} − {score['overlap']} = {score['weight']}",
                ),
                (
                    "每千行权重 D",
                    f"1,000 × {score['weight']} / {d['lines']:,} ≈ {score['density']:.2f}",
                ),
                ("实验评分　100 / (1 + D / 100)", f"{d['score']:.2f} 分"),
            ]
            st.html(
                "".join(
                    f'<div class="score-row"><span>{label}</span><strong>{value}</strong></div>'
                    for label, value in rows
                )
            )
            st.caption(
                f"逐条计权得 {score['original_score']:.2f} 分。合并仅涉及 R003 至 R006，保留全部问题。计算使用未舍入的 D。"
            )
        else:
            st.info("有效代码行数为零，无法评分。")
        st.caption(
            f"本次阈值为 {cfg.length} 行、{cfg.params} 个参数、{cfg.depth} 层嵌套和 {cfg.complexity} 点复杂度。比较前请核对规则和扫描范围。"
        )
    heading("导出完整结果", "导出不受问题详情页的筛选影响")
    st.caption("HTML 和 JSON 含问题附近的源码，分享前请检查内容。")
    formats = {
        "html": ("HTML 报告", "text/html"),
        "csv": ("CSV 清单", "text/csv"),
        "json": ("JSON 数据", "application/json"),
    }
    for col, (kind, content) in zip(st.columns(3), exports(d).items()):
        label, mime = formats[kind]
        col.download_button(
            label,
            content,
            "report." + kind,
            icon=":material/download:",
            width="stretch",
            mime=mime,
            on_click="ignore",
        )


with st.sidebar:
    path, cfg, run = controls()
if run or "data" not in st.session_state:
    analyze(path, cfg)
d = st.session_state.data
origin, old_cfg = st.session_state.origin
if (path, cfg) != (origin, old_cfg):
    st.warning("设置已更改，下方仍为上次结果。点击「开始分析」刷新。")
    st.text("上次分析路径 · " + origin)
summary(d, origin, old_cfg)
tabs = st.tabs(
    ["分析总览", "问题详情", "函数指标", "评分与导出"], key="section", on_change="rerun"
)
for tab, render in zip(tabs, (overview, details, metrics, download)):
    if tab.open:
        with tab:
            if render in (metrics, download):
                render(d, old_cfg)
            else:
                render(d)
