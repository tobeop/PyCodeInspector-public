import json
import subprocess
import sys

import pytest

from core.analyzer import scan
from core.models import Config


@pytest.fixture
def project(tmp_path):
    for name in (
        "src/app.py",
        "src/tests/unit.py",
        "tests/test_app.py",
        "docs/example.py",
        "tests_extra/helper.py",
        "docs_old/guide.py",
        "docs.py",
        ".venv/lib.py",
    ):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("import os\n", encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize(
    "excluded, skipped",
    [
        ((), []),
        (("tests",), ["src/tests", "tests"]),
        (("docs",), ["docs"]),
        (("tests", "docs"), ["docs", "src/tests", "tests"]),
    ],
)
def test_scope(project, excluded, skipped):
    progress = []
    result = scan(project, Config(exclude_dirs=excluded), progress.append)
    expected = {"src/app.py", "tests_extra/helper.py", "docs_old/guide.py", "docs.py"}
    if "tests" not in excluded:
        expected.update({"tests/test_app.py", "src/tests/unit.py"})
    if "docs" not in excluded:
        expected.add("docs/example.py")
    assert {f["file"] for f in result["files"]} == expected
    assert {i["file"] for i in result["issues"]} == expected
    assert result["lines"] == len(expected)
    assert result["excluded_dirs"] == skipped
    assert len(progress) == len(expected) and progress[-1] == 1


def test_explicit_target_takes_priority(project):
    cfg = Config(exclude_dirs=("tests",))
    for target in (project / "tests", project / "tests/test_app.py"):
        result = scan(target, cfg)
        assert [f["file"] for f in result["files"]] == ["test_app.py"]
        assert not result["excluded_dirs"]


def test_prune_before_reading_and_scoring(tmp_path):
    folder = tmp_path / "Tests"
    folder.mkdir()
    (folder / "bad.py").write_text("if :")
    (folder / "demo.py").write_text("import os")
    full = scan(tmp_path)
    assert full["errors"] and full["issues"]
    reduced = scan(tmp_path, Config(exclude_dirs=("tests",)))
    assert reduced["excluded_dirs"] == ["Tests"]
    assert not reduced["errors"] and not reduced["files"]
    assert reduced["score"] is None


def test_cli_exports_scope(project):
    out = project / "reports"
    subprocess.run(
        [
            sys.executable,
            "main.py",
            str(project),
            "--exclude-tests",
            "--exclude-docs",
            "-o",
            str(out),
        ],
        check=True,
    )
    result = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert result["config"]["exclude_dirs"] == ["tests", "docs"]
    assert result["excluded_dirs"] == ["docs", "src/tests", "tests"]
    assert len(result["files"]) == 4
    assert (out / "report.html").is_file() and (out / "report.csv").is_file()
