import ast
import hashlib
import tokenize
from dataclasses import asdict, dataclass, field
from pathlib import Path

from analysis.scoring import explain
from core.models import RULES, Config, Finding
from core.scanner import code_lines, files
from rules import defects, names, structure

DEFAULT = Config()


@dataclass
class ScanCache:
    """只由调用方持有。保留最近一次扫描的文件摘要和结果，不保存完整源码或 AST。"""

    entries: dict = field(default_factory=dict)
    reused: int = 0


def analyze_source(source, filename="example.py", cfg=DEFAULT):
    tree = ast.parse(source, filename)
    # 多条规则共用同一次广度优先遍历，保持原有问题顺序。
    nodes = tuple(ast.walk(tree))
    issues = []
    lines = (
        source.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n")
    )

    def report(rule, node, detail, advice):
        if rule not in cfg.enabled:
            return
        row = node.lineno
        snippet = "\n".join(
            f"{'>' if i == row else ' '} {i:4} | {lines[i - 1][:200]}".rstrip()
            for i in range(max(1, row - 1), min(len(lines), row + 1) + 1)
        )
        issues.append(
            asdict(Finding(filename, row, rule, *RULES[rule], detail, advice, snippet))
        )

    if "R001" in cfg.enabled or "R002" in cfg.enabled:
        names.check(tree, source, report, filename, nodes=nodes)
    functions = structure.inspect(tree, cfg, report, nodes=nodes)
    if "R007" in cfg.enabled or "R008" in cfg.enabled:
        defects.check(tree, report, nodes=nodes)
    return {
        "file": filename,
        "lines": code_lines(source),
        "classes": sum(isinstance(n, ast.ClassDef) for n in nodes),
        "functions": [dict(file=filename, **f) for f in functions],
        "issues": sorted(issues, key=lambda x: (x["line"], x["rule"])),
    }


def scan(path, cfg=DEFAULT, progress=None, *, cache=None):
    if not str(path).strip():
        raise ValueError("请指定检测目录。")
    skipped, errors = [], []
    paths = list(
        files(path, cfg.exclude_dirs, on_exclude=skipped.append, on_error=errors.append)
    )
    result = {
        "project": Path(path).expanduser().resolve().name,
        "config": asdict(cfg),
        "excluded_dirs": sorted(skipped),
        "files": [],
        "errors": errors,
        "functions": [],
        "issues": [],
    }
    updated = {}
    reused = 0
    for i, (name, p) in enumerate(paths, 1):
        try:
            with tokenize.open(p) as stream:
                source = stream.read()
            data = None
            if cache is not None:
                # 内容、配置、路径都一致才能复用。同长度改写也能被发现。
                key = (p, name, cfg, hashlib.sha256(source.encode("utf-8")).digest())
                data = cache.entries.get(key)
            if data is None:
                data = analyze_source(source, name, cfg)
            else:
                reused += 1
            if cache is not None:
                updated[key] = data
            result["files"].append({k: data[k] for k in ("file", "lines", "classes")})
            for group in ("issues", "functions"):
                result[group].extend(data[group])
        except (
            SyntaxError,
            OSError,
            UnicodeError,
            ValueError,
            RecursionError,
            tokenize.TokenError,
        ) as exc:
            errors.append({"file": name, "error": str(exc)})
        if progress:
            progress(i / len(paths))
    if cache is not None:
        cache.entries = updated
        cache.reused = reused
    lines = sum(f["lines"] for f in result["files"])
    scoring = explain(
        result["issues"], lines, enabled=bool(cfg.enabled), partial=bool(errors)
    )
    result.update(
        lines=lines,
        score=scoring["score"],
        scoring=scoring,
        classes=sum(f["classes"] for f in result["files"]),
    )
    return result
