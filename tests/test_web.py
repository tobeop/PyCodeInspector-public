from streamlit.testing.v1 import AppTest


def test_app(tmp_path):
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    assert app.metric[-1].value == "8"
    target = tmp_path / "sample.py"
    target.write_text("x = 1", encoding="utf8")
    app.text_input[0].set_value(str(target))
    app.button[0].click().run()
    assert not app.exception and app.metric[-1].value == "0"
    app.text_input[0].set_value(str(tmp_path / "missing"))
    app.button[0].click().run()
    assert app.error and not app.exception


def test_scan_options(tmp_path):
    for folder in ("src", "tests", "docs", "tests_extra"):
        target = tmp_path / folder
        target.mkdir()
        (target / "main.py").write_text("import os")
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.text_input[0].set_value(str(tmp_path))
    app.button[0].click().run()
    assert app.metric[1].value == "4"
    app.checkbox(key="skip_tests").check().run()
    assert app.warning and app.metric[1].value == "4"
    app.button[0].click().run()
    assert app.metric[1].value == "3"
    app.checkbox(key="skip_docs").check()
    app.button[0].click().run()
    assert not app.exception and app.metric[1].value == "2"
    assert app.session_state["data"]["excluded_dirs"] == ["docs", "tests"]
    app.checkbox(key="skip_tests").uncheck()
    app.checkbox(key="skip_docs").uncheck()
    app.button[0].click().run()
    assert app.metric[1].value == "4"


def test_tabs_filters_and_lazy_export():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert len(app.get("plotly_chart")) == 3
    assert not app.get("download_button")
    app.session_state["section"] = "问题详情"
    app.run()
    assert len(app.selectbox) == 3
    app.selectbox(key="level_filter").select("高风险").run()
    assert len(app.dataframe[0].value) == 1
    assert app.dataframe[0].value.iloc[0]["编号"] == "R007"
    app.selectbox(key="file_filter").select("levels.py").run()
    assert app.info and not app.dataframe
    app.button[0].click().run()
    assert app.session_state["cache"].reused == 2
    assert len(app.dataframe[0].value) == 8
    app.session_state["section"] = "函数指标"
    app.run()
    assert len(app.get("plotly_chart")) == 2
    app.session_state["section"] = "评分与导出"
    app.run()
    assert len(app.get("download_button")) == 3
    assert not app.exception


def test_zero_rules_and_empty_scope(tmp_path):
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    for option in app.checkbox:
        option.uncheck()
    app.button[0].click().run()
    assert app.error and not app.exception
    app.checkbox(key="R001").check()
    app.text_input[0].set_value(str(tmp_path))
    app.button[0].click().run()
    assert app.info and not app.metric and not app.exception
