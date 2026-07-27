# Markdown 文件 I/O 工具
# 所有文件存放在 data/ 目录下，按子目录分类（world_building / plot_outline / chapters / person）

import os

# 项目根目录（agent/tools/ 的父级的父级 → NovelAgentSystem/）
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

_ALLOWED_SUBDIRS = {"world_building", "plot_outline", "chapters", "person"}


def _validate_subdir(subdir: str) -> bool:
    return subdir in _ALLOWED_SUBDIRS


def _validate_filename(name: str) -> bool:
    return bool(name) and "/" not in name and "\\" not in name and ".." not in name


def _data_path(subdir: str, filename: str = None) -> str:
    if not _validate_subdir(subdir):
        raise ValueError(f"Invalid subdirectory: {subdir}")
    if filename and not _validate_filename(filename):
        raise ValueError(f"Invalid filename: {filename}")
    path = os.path.join(DATA_DIR, subdir)
    os.makedirs(path, exist_ok=True)
    if filename:
        return os.path.join(path, filename)
    return path


def list_markdown_files(subdir: str) -> list[str]:
    """列出指定子目录下所有 .md 文件名"""
    path = _data_path(subdir)
    if not os.path.isdir(path):
        return []
    files = [f for f in os.listdir(path) if f.endswith(".md")]
    return sorted(files)


def read_markdown(subdir: str, filename: str = None) -> str:
    """
    读取指定子目录下的 .md 文件内容
    若 filename 为 None，则读取该目录下所有 .md 并拼接返回
    """
    if filename:
        fpath = os.path.join(_data_path(subdir), filename)
        if not os.path.isfile(fpath):
            return ""
        with open(fpath, encoding="utf-8") as f:
            return f.read()

    path = _data_path(subdir)
    if not os.path.isdir(path):
        return ""
    parts = []
    for fname in sorted(os.listdir(path)):
        if fname.endswith(".md"):
            fpath = os.path.join(path, fname)
            with open(fpath, encoding="utf-8") as f:
                parts.append(f"--- {fname} ---\n{f.read()}")
    return "\n\n".join(parts)


def write_markdown(subdir: str, filename: str, content: str) -> str:
    """写入 .md 文件，返回完整路径"""
    if not filename.endswith(".md"):
        filename += ".md"
    fpath = os.path.join(_data_path(subdir), filename)
    with open(fpath, "w", encoding="utf-8") as f:
        f.write(content)
    return fpath


def append_markdown(subdir: str, filename: str, content: str) -> str:
    """追加内容到已有 .md 文件尾部"""
    if not filename.endswith(".md"):
        filename += ".md"
    fpath = os.path.join(_data_path(subdir), filename)
    existing = ""
    if os.path.isfile(fpath):
        with open(fpath, encoding="utf-8") as f:
            existing = f.read().strip()
    full = f"{existing}\n\n{content}" if existing else content
    with open(fpath, "w", encoding="utf-8") as f:
        f.write(full)
    return fpath


def delete_markdown(subdir: str, filename: str) -> bool:
    """删除指定 .md 文件"""
    if not filename.endswith(".md"):
        filename += ".md"
    fpath = os.path.join(_data_path(subdir), filename)
    if os.path.isfile(fpath):
        os.remove(fpath)
        return True
    return False
