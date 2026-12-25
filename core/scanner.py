import os
import io
import tokenize
from pathlib import Path

SKIP = {
    ".git",
    ".local",
    ".venv",
    "venv",
    ".tox",
    "build",
    "dist",
    "__pycache__",
    "node_modules",
    "site-packages",
}


def files(path):
    path = Path(path).expanduser()
    if path.is_symlink():
        raise ValueError("请直接选择源码路径，跳过符号链接。")
    path = path.resolve(strict=True)
    if path.is_file():
        if not allowed(path):
            raise ValueError("请选择 .py 源文件或项目文件夹。")
        yield path.name, path
        return

    def failed(error):
        raise error

    for root, dirs, names in os.walk(path, onerror=failed):
        dirs[:] = sorted(
            d
            for d in dirs
            if d.lower() not in SKIP and not (Path(root) / d).is_symlink()
        )
        for name in sorted(names):
            p = Path(root) / name
            if allowed(p):
                yield p.relative_to(path).as_posix(), p


def allowed(p):
    return (
        p.suffix.lower() == ".py"
        and not p.is_symlink()
        and not p.name.startswith(".credentials")
    )


def code_lines(source):
    ignored = {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENDMARKER,
    }
    active = set()
    for t in tokenize.generate_tokens(io.StringIO(source).readline):
        if t.type not in ignored:
            active.update(range(t.start[0], t.end[0] + 1))
    return len(active)
