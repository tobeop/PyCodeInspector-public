from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from core.analyzer import scan
from core.models import RULES, Config
from visualization.report import exports

st.set_page_config(page_title="PyCodeInspector", layout="wide")
st.markdown(
    """<style>
.block-container{padding-top:3.8rem;max-width:1420px}
[data-testid="stMetric"]{background:white;border:1px solid #dae4e9;border-radius:14px;padding:12px 16px}
[data-testid="stMetricValue"]{font-size:1.7rem}
header[data-testid="stHeader"]{background:transparent}
</style>""",
    unsafe_allow_html=True,
)
demo = str(Path(__file__).resolve().parent / "examples")
with st.sidebar:
    st.header("检测设置")
    st.caption("选择本机的 .py 文件或项目目录")
    path = st.text_input("源码路径", demo)
    st.caption("扫描范围 · 仅对所选目录下的子目录生效")
    left, right = st.columns(2)
    skip_tests = left.checkbox("排除 tests", key="skip_tests")
    skip_docs = right.checkbox("排除 docs", key="skip_docs")
    excluded = tuple(
        name for name, skip in (("tests", skip_tests), ("docs", skip_docs)) if skip
    )
    run = st.button("开始分析", type="primary", width="stretch")
    st.divider()
    st.subheader("规则阈值")
    st.caption("超过设定值时报告")
    length = st.number_input("函数行数", 1, value=50)
    params = st.number_input("参数数量", 0, value=5)
    depth = st.number_input("嵌套深度", 0, value=4)
    cc = st.number_input("圈复杂度", 1, value=10)
    with st.expander("选择规则"):
        enabled = tuple(
            k for k, v in RULES.items() if st.checkbox(k + " " + v[0], True)
        )
    cfg = Config(length, params, depth, cc, enabled, exclude_dirs=excluded)

st.caption("PYCODEINSPECTOR     /     PYTHON 静态分析")
st.title("源代码质量分析")
if run or "data" not in st.session_state:
    if not enabled:
        st.error("请至少选择一条检测规则。")
        st.stop()
    bar = st.progress(0, text="正在解析源码")
    try:
        st.session_state.data = scan(path, cfg, lambda p: bar.progress(p))
        st.session_state.origin = (path, cfg)
    except (OSError, ValueError) as exc:
        st.error(f"无法读取源码，请检查路径。{exc}")
        st.stop()
    finally:
        bar.empty()
d = st.session_state.data
origin, old_cfg = st.session_state.origin
if (path, cfg) != (origin, old_cfg):
    st.warning("设置已更改，下方仍为上次结果。点击「开始分析」刷新。")
st.text(("演示样例  ·  " if origin == demo else "分析路径  ·  ") + origin)
if old_cfg.exclude_dirs:
    scope = "、".join(old_cfg.exclude_dirs)
    st.caption(f"本次排除 {scope} 子目录，实际跳过 {len(d['excluded_dirs'])} 个。")
    if d["excluded_dirs"]:
        with st.expander("查看跳过的子目录"):
            st.text("\n".join(d["excluded_dirs"]))
if d["errors"]:
    with st.expander(f"有 {len(d['errors'])} 个文件解析失败，已排除", expanded=True):
        st.dataframe(d["errors"], hide_index=True)
if not d["files"]:
    if d["excluded_dirs"] and not d["errors"]:
        st.info("当前范围内没有 Python 文件。可取消目录排除后重新分析。")
    else:
        st.info("没有成功解析的 Python 文件。请检查路径或源码版本。")
    st.stop()

func = pd.DataFrame(d["functions"])
issues = pd.DataFrame(d["issues"])
cols = st.columns(5)
for c, (label, value) in zip(
    cols,
    [
        ("实验评分", d["score"] if d["score"] is not None else "—"),
        ("已分析文件", len(d["files"])),
        ("有效代码行", d["lines"]),
        ("函数数量", len(func)),
        ("问题数量", len(issues)),
    ],
):
    c.metric(label, value)
if d["lines"] < 100:
    st.caption(
        "样本小于 100 行，评分易受个别问题影响。"
        + ("演示样例故意包含缺陷。" if origin == demo else "")
    )
overview, detail, metrics, download = st.tabs(
    ["分析总览", "问题详情", "函数指标", "报告导出"]
)
colors = [
    "#0B8B80",
    "#284865",
    "#DF9449",
    "#729EC2",
    "#AC6981",
    "#7B7FBE",
    "#7FAC70",
    "#BB694E",
]


def chart(fig, title):
    fig.update_layout(
        height=325,
        title=title,
        margin=dict(t=58, b=25, l=20, r=25),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font_color="#19394E",
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


with overview:
    st.caption(
        f"共 {d['classes']} 个类 · 已启用 {len(old_cfg.enabled)} 条规则 · 平均圈复杂度 "
        + (f"{func.complexity.mean():.2f}" if len(func) else "—")
    )
    if issues.empty:
        st.success("当前启用的规则没有命中问题。")
    else:
        a, b = st.columns(2)
        with a:
            chart(
                px.pie(
                    issues, names="title", hole=0.63, color_discrete_sequence=colors
                ),
                "问题类型分布",
            )
        with b:
            counts = issues.file.value_counts().head(10).sort_values()
            chart(
                px.bar(
                    x=counts.values,
                    y=counts.index,
                    orientation="h",
                    text_auto=True,
                    labels={"x": "问题数", "y": ""},
                    color_discrete_sequence=colors,
                ),
                "问题最多的文件",
            )
        chart(
            px.pie(
                issues,
                names="severity",
                color="severity",
                color_discrete_map={
                    "高风险": "#BC5036",
                    "警告": "#DE963F",
                    "提示": "#0B8B80",
                },
            ),
            "问题级别分布",
        )
with detail:
    if issues.empty:
        st.info("无问题记录。")
    else:
        a, b, c = st.columns(3)
        name = a.selectbox("文件", ["全部"] + sorted(issues.file.unique()))
        kind = b.selectbox("规则", ["全部"] + sorted(issues.title.unique()))
        level = c.selectbox("级别", ["全部"] + sorted(issues.severity.unique()))
        selected = issues.copy()
        for key, val in (("file", name), ("title", kind), ("severity", level)):
            if val != "全部":
                selected = selected[selected[key] == val]
        st.caption(f"筛选后共 {len(selected)} 条。选择表格中的一行查看上下文。")
        if len(selected):
            table = selected[
                ["file", "line", "rule", "title", "severity", "detail"]
            ].copy()
            table.columns = ["文件", "行号", "编号", "问题类型", "级别", "说明"]
            event = st.dataframe(
                table,
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row",
                width="stretch",
            )
            row = (event.selection.rows or [0])[0]
            item = selected.iloc[row if row < len(selected) else 0]
            st.text(f"{item.file}:{item.line}  ·  {item.detail}")
            st.code(item.snippet, language="python")
            st.info(item.advice)
with metrics:
    if not len(func):
        st.info("未发现函数定义。")
    else:
        a, b = st.columns(2)
        with a:
            chart(
                px.histogram(
                    func,
                    x="complexity",
                    labels={"complexity": "复杂度"},
                    color_discrete_sequence=colors,
                ),
                "圈复杂度分布",
            )
        with b:
            chart(
                px.scatter(
                    func,
                    x="length",
                    y="complexity",
                    hover_name="name",
                    hover_data=["file", "line"],
                    labels={"length": "行数", "complexity": "复杂度"},
                    color_discrete_sequence=colors,
                ),
                "函数长度与复杂度",
            )
        st.dataframe(
            func.sort_values("complexity", ascending=False).rename(
                columns=dict(
                    file="文件",
                    name="函数名",
                    line="行号",
                    length="长度",
                    parameters="参数",
                    depth="深度",
                    complexity="复杂度",
                )
            ),
            hide_index=True,
            width="stretch",
        )
with download:
    st.subheader("导出本次结果")
    st.caption("HTML 与 JSON 包含问题附近的源码，请在分享前检查内容。")
    for col, (kind, content) in zip(st.columns(3), exports(d).items()):
        col.download_button(
            "下载 " + kind.upper(),
            content,
            "report." + kind,
            width="stretch",
            mime={"csv": "text/csv", "json": "application/json", "html": "text/html"}[
                kind
            ],
        )
    st.markdown("**评分说明**")
    st.write(
        "提示、警告和高风险分别按 1、3、5 加权。每千行加权问题数为 D，评分为 100 / (1 + D / 100)。比较前请核对扫描范围、规则和阈值。"
    )
