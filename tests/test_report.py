from core.analyzer import scan
from visualization.report import exports


def test_empty_report(tmp_path):
    html = exports(scan(tmp_path))["html"].decode("utf-8")
    assert '<select id="file-filter">' in html
    assert '<select id="severity-filter">' in html
    assert html.count('<option value="">全部</option>') == 2
    assert "显示 0 / 共 0 条" in html
    assert '<p id="empty-results">无命中记录。</p>' in html
    assert "<details data-file=" not in html


def test_chinese_filename(tmp_path):
    (tmp_path / "订单.py").write_text("import sys\n", encoding="utf-8")
    html = exports(scan(tmp_path))["html"].decode("utf-8")
    assert '<option value="订单.py">订单.py</option>' in html
    assert '<option value="提示">提示</option>' in html
    assert '<option value="警告">警告</option>' in html
    assert '<option value="高风险">高风险</option>' in html
    assert '<details data-file="订单.py" data-severity="提示">' in html
    assert "显示 1 / 共 1 条" in html
    assert '<p id="empty-results" hidden>' in html


def test_report_escapes_source_and_filename(tmp_path):
    (tmp_path / "a&b.py").write_text(
        "import sys # <script>alert(1)</script>\n", encoding="utf-8"
    )
    html = exports(scan(tmp_path))["html"].decode("utf-8")
    assert '<option value="a&amp;b.py">a&amp;b.py</option>' in html
    assert 'data-file="a&amp;b.py"' in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html
