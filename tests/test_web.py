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
