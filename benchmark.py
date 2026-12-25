"""固定版本对照实验。只解析抽取的 .py，不导入样本。"""

import json
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

from radon.complexity import cc_visit

from core.analyzer import scan

SAMPLES = {
    "requests": ("psf/requests", "v2.32.3", "0e322af87745eff34caffe4df68456ebc20d9068"),
    "flask": ("pallets/flask", "3.1.0", "ab8149664182b662453a563161aa89013c806dc9"),
    "click": ("pallets/click", "8.1.8", "934813e4d421071a1b3db3973c02fe2721359a6e"),
}


def prepare(package, repo, tag, commit, *, full=False):
    base = Path(".local").resolve()
    base.mkdir(exist_ok=True)
    archive = base / (package + ".zip")
    if not archive.exists():
        urllib.request.urlretrieve(
            f"https://codeload.github.com/{repo}/zip/refs/tags/{tag}", archive
        )
    root = base / ("scan-samples" if full else commit) / package
    extracted = set()
    with zipfile.ZipFile(archive) as z:
        if z.comment.decode() != commit:
            raise ValueError(f"{tag} 提交与实验记录不符")
        for name in z.namelist():
            parts = name.split("/")
            if (full or parts[1:3] == ["src", package]) and name.endswith(".py"):
                path = root.joinpath(*parts[1 if full else 3 :]).resolve()
                if not path.is_relative_to(root):
                    raise ValueError(name)
                path.parent.mkdir(exist_ok=True, parents=True)
                extracted.add(path)
                content = z.read(name)
                if path.exists() and path.read_bytes() != content:
                    raise ValueError(f"实验缓存已被修改，请另存后移开该文件：{path}")
                if not path.exists():
                    path.write_bytes(content)
    if not extracted or extracted != set(root.rglob("*.py")):
        raise ValueError(f"实验目录中 Python 文件与固定版本不符：{root}")
    return root


def compare(root):
    start = time.perf_counter()
    d = scan(root)
    elapsed = round(time.perf_counter() - start, 4)
    if not d["files"] or d["errors"]:
        raise ValueError(d["errors"])
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--isolated",
            "--no-cache",
            "--ignore-noqa",
            "--select",
            "F401,F841",
            "--output-format",
            "json",
            str(root),
        ],
        capture_output=True,
        encoding="utf8",
    )
    if run.returncode not in (0, 1):
        raise RuntimeError(run.stderr)
    out = json.loads(run.stdout)
    diff = {}
    for own, other in [("R001", "F841"), ("R002", "F401")]:
        first = {(i["file"], i["line"]) for i in d["issues"] if i["rule"] == own}
        second = {
            (Path(i["filename"]).relative_to(root).as_posix(), i["location"]["row"])
            for i in out
            if i["code"] == other
        }
        diff[own] = dict(
            common=len(first & second),
            only_here=sorted(first - second),
            only_ruff=sorted(second - first),
        )
    reference = {}
    for item in d["files"]:
        path = item["file"]
        for f in cc_visit((root / path).read_text(encoding="utf8")):
            if not hasattr(f, "methods"):
                reference[path, f.lineno, f.name] = f.complexity
    delta = []
    matched = 0
    for f in d["functions"]:
        key = (f["file"], f["line"], f["name"])
        if key in reference:
            matched += 1
            if f["complexity"] != reference[key]:
                delta.append([*key, f["complexity"], reference[key]])
    values = [x["complexity"] for x in d["functions"]]
    return dict(
        files=len(d["files"]),
        lines=d["lines"],
        functions=len(values),
        issues=len(d["issues"]),
        mean_cc=round(sum(values) / len(values), 2),
        max_cc=max(values),
        score=d["score"],
        scoring=d["scoring"],
        seconds=elapsed,
        by_rule={
            k: sum(i["rule"] == k for i in d["issues"]) for k in d["config"]["enabled"]
        },
        ruff=diff,
        radon_pairs=matched,
        radon_differences=delta,
    )


if __name__ == "__main__":
    output = {}
    for package, info in SAMPLES.items():
        row = compare(prepare(package, *info))
        output[package] = dict(repo=info[0], tag=info[1], commit=info[2], **row)
        print(
            package,
            {
                k: (len(v) if isinstance(v, list) else v)
                for k, v in row.items()
                if k != "ruff"
            },
        )
        print(
            {
                k: (v["common"], len(v["only_here"]), len(v["only_ruff"]))
                for k, v in row["ruff"].items()
            }
        )
    Path("results").mkdir(exist_ok=True)
    Path("results/benchmark.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
