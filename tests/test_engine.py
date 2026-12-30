import os
from pathlib import Path

import pytest

from core import analyzer
from core.analyzer import ScanCache, scan
from core.models import Config


def test_same_length_edit_and_deleted_files(tmp_path, monkeypatch):
    first = tmp_path / "a.py"
    first.write_text("import os\n")
    other = tmp_path / "b.py"
    other.write_text("import re\n")
    calls = []
    actual = analyzer.analyze_source

    def counted(source, filename, cfg):
        calls.append(filename)
        return actual(source, filename, cfg)

    monkeypatch.setattr(analyzer, "analyze_source", counted)
    cache = ScanCache()
    original = scan(tmp_path, cache=cache)
    assert cache.reused == 0
    assert scan(tmp_path, cache=cache) == original
    assert cache.reused == 2 and calls == ["a.py", "b.py"]

    # 时间戳和文件大小均不变，仍须识别源码变化。
    previous = first.stat()
    first.write_text("import io\n")
    os.utime(first, ns=(previous.st_atime_ns, previous.st_mtime_ns))
    updated = scan(tmp_path, cache=cache)
    assert cache.reused == 1 and calls == ["a.py", "b.py", "a.py"]
    assert "io" in updated["issues"][0]["detail"]
    other.unlink()
    assert scan(tmp_path, cache=cache) == scan(tmp_path)
    assert len(cache.entries) == 1


def test_config_failure_and_recovery(tmp_path):
    f = tmp_path / "check.py"
    f.write_text("def f(x, y): pass")
    cache = ScanCache()
    assert not scan(f, cache=cache)["issues"]
    cfg = Config(params=1)
    assert scan(f, cfg, cache=cache)["issues"][0]["rule"] == "R004"
    assert cache.reused == 0
    f.write_text("if :")
    bad = scan(f, cfg, cache=cache)
    assert bad["errors"] and not bad["files"] and not cache.entries
    f.write_text("def f(x, y): pass")
    assert scan(f, cfg, cache=cache) == scan(f, cfg)
    assert not cache.reused


def test_cache_isolation_and_no_execution(tmp_path):
    for folder in ("one", "two"):
        sub = tmp_path / folder
        sub.mkdir()
        (sub / "x.py").write_text("raise RuntimeError('should never run')\n")
    a, b = ScanCache(), ScanCache()
    scan(tmp_path / "one", cache=a)
    scan(tmp_path / "one", cache=b)
    assert a.reused == b.reused == 0
    assert scan(tmp_path / "two", cache=a)["files"]
    assert a.reused == 0


def test_disabled_groups_are_not_run(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Disabled rules should not run")

    monkeypatch.setattr(analyzer.names, "check", fail)
    monkeypatch.setattr(analyzer.defects, "check", fail)
    result = scan(Path("examples"), Config(enabled=("R006",)))
    assert [i["rule"] for i in result["issues"]] == ["R006"]
    assert len(result["functions"]) == 3


def test_unreadable_subdirectory_does_not_drop_good_files(tmp_path, monkeypatch):
    from core import scanner

    (tmp_path / "ok.py").write_text("x = 1")

    def walk(path, topdown, onerror):
        yield str(path), [], ["ok.py"]
        onerror(PermissionError(13, "denied", str(path / "blocked")))

    monkeypatch.setattr(scanner.os, "walk", walk)
    data = scan(tmp_path)
    assert data["files"][0]["file"] == "ok.py"
    assert data["errors"][0]["file"] == "blocked"
    assert data["scoring"]["partial"]


def test_encoding_and_separator_alignment(tmp_path):
    path = tmp_path / "编码.py"
    path.write_bytes("# coding: gbk\ns = '中文'\nimport io\n".encode("gbk"))
    assert "中文" in scan(path)["issues"][0]["snippet"]
    source = "s = 'left\u2028right'\nimport os\n"
    issue = analyzer.analyze_source(source)["issues"][0]
    assert issue["line"] == 2 and ">    2 | import os" in issue["snippet"]
    assert issue["snippet"].endswith("import os")
