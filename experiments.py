"""复核三仓库的目录筛选和扫描耗时。只用固定的、已知的历史版本作对照。"""

import argparse
import json
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from benchmark import SAMPLES, prepare
from core.analyzer import ScanCache, scan
from core.models import Config

BASE = "51eeb686348ef7f0ad2124f6d3d5a143f89a574e"
FIELDS = ("files", "issues", "functions", "errors")


def scopes(root):
    full = scan(root)
    results = {}
    for skip in [(), ("tests",), ("docs",), ("tests", "docs")]:
        report = scan(root, Config(exclude_dirs=skip)) if skip else full
        for key in FIELDS:
            expected = [
                row
                for row in full[key]
                if not set(Path(row["file"]).parts[:-1]).intersection(skip)
            ]
            if expected != report[key]:
                raise ValueError(f"{root.name}/{skip}/{key} 筛选结果不一致")
        results["+".join(skip) or "default"] = {
            "files": len(report["files"]),
            "lines": report["lines"],
            "issues": len(report["issues"]),
            "errors": len(report["errors"]),
            "excluded_dirs": report["excluded_dirs"],
        }
    return results


# 在独立进程中导入各自版本的分析器。计时区间仅包含 scan。
WORKER = """
import json, sys, time
from core.analyzer import scan
source, mode = sys.argv[1:]
kwargs = {}
if mode == 'new':
    from core.analyzer import ScanCache
    kwargs['cache'] = ScanCache()
start = time.perf_counter()
report = scan(source, **kwargs)
elapsed = time.perf_counter() - start
repeat = None
if mode == 'new':
    start = time.perf_counter()
    second = scan(source, **kwargs)
    repeat = time.perf_counter() - start
    if report != second or kwargs['cache'].reused != len(report['files']):
        raise ValueError('cache mismatch')
print(json.dumps([elapsed, repeat, report], ensure_ascii=True))
"""


def measure(root, count):
    clock = {"before": [], "new": [], "repeat": []}
    with tempfile.TemporaryDirectory(dir=".local") as folder:
        base = Path(folder)
        archive = base / "source.zip"
        subprocess.run(
            [
                "git",
                "archive",
                "--format=zip",
                "-o",
                str(archive),
                BASE,
                "analysis",
                "core",
                "rules",
            ],
            check=True,
        )
        with zipfile.ZipFile(archive) as z:
            z.extractall(base)
        for round_id in range(count):
            reports = {}
            modes = ("before", "new") if round_id % 2 == 0 else ("new", "before")
            for mode in modes:
                output = subprocess.check_output(
                    [sys.executable, "-B", "-c", WORKER, str(root), mode],
                    cwd=base if mode == "before" else Path.cwd(),
                )
                elapsed, repeat, reports[mode] = json.loads(output)
                clock[mode].append(elapsed)
                if repeat is not None:
                    clock["repeat"].append(repeat)
            before, new = reports["before"], reports["new"]
            for key in (*FIELDS, "lines", "classes", "config", "excluded_dirs"):
                if before[key] != new[key]:
                    raise ValueError(f"版本差异：{key}")
            if before["score"] != new["scoring"]["original_score"] or new["errors"]:
                raise ValueError("对照评分无法复现或存在未解析文件")
            print(
                f"完成 {round_id + 1}/{count} 轮，新旧版本的文件、函数与问题清单一致。",
                flush=True,
            )

    med = {key: statistics.median(values) for key, values in clock.items()}
    return {
        "base": BASE,
        "python": platform.python_version(),
        "platform": platform.system(),
        "rounds": count,
        "files": len(new["files"]),
        "functions": len(new["functions"]),
        "issues": len(new["issues"]),
        "lines": new["lines"],
        "seconds": clock,
        "median_seconds": med,
        "time_reduction_pct": round(100 * (1 - med["new"] / med["before"]), 2),
        "equivalent_findings": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=7)
    parser.add_argument("-o", type=Path, default=Path("reports/experiments.json"))
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("轮数应大于零")
    started = time.perf_counter()
    roots = {k: prepare(k, *v, full=True) for k, v in SAMPLES.items()}
    root = next(iter(roots.values())).parent
    observed = {p.resolve() for p in root.rglob("*.py")}
    expected = {p.resolve() for sub in roots.values() for p in sub.rglob("*.py")}
    if observed != expected:
        raise ValueError("样本目录中有额外源码，请核对 .local/scan-samples")
    result = {
        "scope": {k: scopes(v) for k, v in roots.items()},
        "performance": measure(root, args.rounds),
    }
    args.o.parent.mkdir(exist_ok=True, parents=True)
    args.o.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(f"总用时 {time.perf_counter() - started:.2f} 秒。详见 {args.o}")


if __name__ == "__main__":
    main()
