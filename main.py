import argparse
from pathlib import Path

from core.analyzer import scan
from core.models import Config
from visualization.report import exports


def main():
    parser = argparse.ArgumentParser(
        description="PyCodeInspector · 分析本地 Python 源码"
    )
    parser.add_argument("path")
    parser.add_argument("-o", "--output", default="reports")
    parser.add_argument(
        "--exclude-tests", action="store_true", help="跳过 tests 子目录"
    )
    parser.add_argument("--exclude-docs", action="store_true", help="跳过 docs 子目录")
    args = parser.parse_args()
    excluded = tuple(
        name
        for name, skip in (("tests", args.exclude_tests), ("docs", args.exclude_docs))
        if skip
    )
    try:
        d = scan(args.path, Config(exclude_dirs=excluded))
    except (OSError, ValueError) as e:
        parser.error(str(e))
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    for kind, content in exports(d).items():
        (out / ("report." + kind)).write_bytes(content)
    if excluded:
        print(
            f"排除 {', '.join(excluded)} | 实际跳过 {len(d['excluded_dirs'])} 个子目录"
        )
    print(
        f"{d['project']} | 成功 {len(d['files'])} | 失败 {len(d['errors'])} | 问题 {len(d['issues'])} | 评分 {d['score']} | {out.resolve()}"
    )
    score = d["scoring"]
    if d["score"] is not None:
        print(
            f"原始权重 {score['raw_weight']} | 结构重叠减去 {score['overlap']} | "
            f"每千行权重 {score['density']} | 逐条计权评分 {score['original_score']}"
        )
    if d["errors"]:
        print("有内容未能解析，统计仅覆盖成功的文件。详情见 report.json。")
    if d["errors"] or not d["files"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
