import ast
import tokenize
from dataclasses import asdict
from pathlib import Path
from core.models import RULES, Config, Finding
from core.scanner import files, code_lines
from rules import structure, names, defects
from analysis.scoring import evaluate


def analyze_source(source, filename="example.py", cfg=Config()):
    tree = ast.parse(source, filename)
    issues = []
    lines = source.splitlines()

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

    names.check(tree, source, report, filename)
    functions = structure.inspect(tree, cfg, report)
    defects.check(tree, report)
    return dict(
        file=filename,
        lines=code_lines(source),
        classes=sum(isinstance(n, ast.ClassDef) for n in ast.walk(tree)),
        functions=[dict(file=filename, **f) for f in functions],
        issues=sorted(issues, key=lambda x: (x["line"], x["rule"])),
    )


def scan(path, cfg=Config(), progress=None):
    if not str(path).strip():
        raise ValueError("请指定检测目录。")
    skipped = []
    paths = list(files(path, cfg.exclude_dirs, on_exclude=skipped.append))
    result = dict(
        project=Path(path).expanduser().resolve().name,
        config=asdict(cfg),
        excluded_dirs=sorted(skipped),
        files=[],
        errors=[],
        functions=[],
        issues=[],
    )
    for i, (name, p) in enumerate(paths, 1):
        try:
            with tokenize.open(p) as stream:
                data = analyze_source(stream.read(), name, cfg)
            result["files"].append({k: data[k] for k in ("file", "lines", "classes")})
            for key in ("issues", "functions"):
                result[key].extend(data[key])
        except (
            SyntaxError,
            OSError,
            UnicodeError,
            ValueError,
            RecursionError,
            tokenize.TokenError,
        ) as exc:
            result["errors"].append(dict(file=name, error=str(exc)))
        if progress:
            progress(i / len(paths))
    lines = sum(f["lines"] for f in result["files"])
    result.update(
        lines=lines,
        score=evaluate(result["issues"], lines) if cfg.enabled else None,
        classes=sum(f["classes"] for f in result["files"]),
    )
    return result
