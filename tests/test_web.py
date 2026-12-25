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
