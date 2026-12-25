import io
import os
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


def files(path, exclude_dirs=(), *, on_exclude=None, on_error=None):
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
        if on_error is None or not error.filename:
            raise error
        relative = Path(error.filename).relative_to(path).as_posix()
        on_error({"file": relative, "error": error.strerror or type(error).__name__})

    excluded = {name.lower() for name in exclude_dirs}
    for root, dirs, names in os.walk(path, topdown=True, onerror=failed):
        # 在进入子目录前剪枝。只匹配完整目录名，不影响明确指定的扫描起点。
        keep = []
        for name in sorted(dirs):
            child = Path(root) / name
            if name.lower() in SKIP or child.is_symlink():
                continue
            if name.lower() in excluded:
                if on_exclude is not None:
                    on_exclude(child.relative_to(path).as_posix())
                continue
            keep.append(name)
        dirs[:] = keep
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
