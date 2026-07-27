import json
import logging
import os
import re
import sys
import threading
import time
import uuid

from flask import Flask, render_template, request, redirect, url_for, jsonify

# 确保项目根目录在 Python 路径中，以便导入 agent/ 下的模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from web.markdown_parser import parse_markdown_tree
except ImportError:
    from markdown_parser import parse_markdown_tree

app = Flask(__name__)

logger = logging.getLogger("novelforge")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(_h)

# data/ 目录路径（存放所有 md 文件）
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


# 文件分类配置：URL 中的 category → 目录名 + 显示标签
# 如需新增分类，在此添加条目
CATEGORIES = {
    "world":    {"dir": "world_building", "label": "世界观设定"},
    "plot":     {"dir": "plot_outline",   "label": "情节梗概"},
    "chapters": {"dir": "chapters",       "label": "章节"},
    "person":   {"dir": "person",         "label": "人物设定"},
}

CATEGORY_KEYS = set(CATEGORIES.keys())


def _validate_category(key: str) -> bool:
    return key in CATEGORY_KEYS


def _validate_filename(name: str) -> bool:
    return bool(name) and "/" not in name and "\\" not in name and ".." not in name


def _list_md(category_key: str) -> list[dict]:
    if not _validate_category(category_key):
        return []
    info = CATEGORIES[category_key]
    path = os.path.join(DATA_DIR, info["dir"])
    os.makedirs(path, exist_ok=True)
    files = []
    for fname in sorted(os.listdir(path)):
        if not fname.endswith(".md"):
            continue
        fpath = os.path.join(path, fname)
        stat = os.stat(fpath)
        files.append({
            "name": fname,
            "size": stat.st_size,
            "mtime": stat.st_mtime,
            "preview": _preview(fpath),
            "h1": _extract_h1_from_file(fpath),
        })
    return files


def _preview(fpath: str, lines: int = 3) -> str:
    try:
        with open(fpath, encoding="utf-8") as f:
            first_lines = [next(f) for _ in range(lines)]
        return "".join(first_lines).strip()
    except (StopIteration, IOError):
        return ""


def _read_file(category_key: str, filename: str) -> str | None:
    if not _validate_category(category_key) or not _validate_filename(filename):
        return None
    info = CATEGORIES.get(category_key)
    if not info:
        return None
    fpath = os.path.join(DATA_DIR, info["dir"], filename)
    if not os.path.isfile(fpath):
        return None
    with open(fpath, encoding="utf-8") as f:
        return f.read()


def _write_file(category_key: str, filename: str, content: str) -> str:
    if not _validate_category(category_key) or not _validate_filename(filename):
        raise ValueError("Invalid category or filename")
    info = CATEGORIES[category_key]
    path = os.path.join(DATA_DIR, info["dir"])
    os.makedirs(path, exist_ok=True)
    fpath = os.path.join(path, filename)
    with open(fpath, "w", encoding="utf-8") as f:
        f.write(content)
    return fpath


def _delete_file(category_key: str, filename: str) -> bool:
    if not _validate_category(category_key) or not _validate_filename(filename):
        return False
    info = CATEGORIES.get(category_key)
    if not info:
        return False
    fpath = os.path.join(DATA_DIR, info["dir"], filename)
    if os.path.isfile(fpath):
        os.remove(fpath)
        return True
    return False


def _rename_file(category_key: str, old_name: str, new_name: str) -> bool:
    if not _validate_category(category_key) or not _validate_filename(old_name) or not _validate_filename(new_name):
        return False
    info = CATEGORIES.get(category_key)
    if not info:
        return False
    path = os.path.join(DATA_DIR, info["dir"])
    old_path = os.path.join(path, old_name)
    new_path = os.path.join(path, new_name)
    if not os.path.isfile(old_path) or old_path == new_path:
        return False
    os.makedirs(path, exist_ok=True)
    os.rename(old_path, new_path)
    return True


def _stats() -> dict:
    """首页侧边栏统计：各类文件数量"""
    return {
        "world_count": len(_list_md("world")),
        "plot_count": len(_list_md("plot")),
        "chapter_count": len(_list_md("chapters")),
        "person_count": len(_list_md("person")),
    }


# ─── 项目元信息（作品名 / 作者）─────────────────
PROJECT_FILE = os.path.join(DATA_DIR, ".project.json")


def _load_project() -> dict:
    try:
        with open(PROJECT_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (IOError, json.JSONDecodeError):
        return {"name": "未命名作品", "author": "未设置"}


def _save_project(data: dict):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(PROJECT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _safe_filename(title: str, ext: str = ".md") -> str:
    name = re.sub(r"[^\w\u4e00-\u9fff]", "_", title.strip()[:40])
    name = re.sub(r"_+", "_", name).strip("_")
    if not name:
        name = f"untitled_{int(time.time())}"
    ts = time.strftime("_%Y%m%d_%H%M%S")
    return f"{name}{ts}{ext}"


def _extract_h1(content: str) -> str | None:
    m = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    return m.group(1).strip() if m else None


def _extract_h1_from_file(fpath: str) -> str | None:
    try:
        with open(fpath, encoding="utf-8") as f:
            return _extract_h1(f.read())
    except IOError:
        return None


def _h1_to_filename(h1_text: str) -> str:
    return _safe_filename(h1_text)


# ─── 首页 ──────────────────────────────────────
@app.route("/")
def index():
    project = _load_project()
    return render_template(
        "index.html",
        world_files=_list_md("world"),
        plot_files=_list_md("plot"),
        chapter_files=_list_md("chapters"),
        person_files=_list_md("person"),
        stats=_stats(),
        project=project,
    )


# ─── 项目元信息 API（作品名 / 作者）──────────────
@app.route("/api/project", methods=["GET", "POST"])
def api_project():
    if request.method == "POST":
        data = request.get_json(force=True)
        current = _load_project()
        if "name" in data:
            current["name"] = data["name"].strip() or "未命名作品"
        if "author" in data:
            current["author"] = data["author"].strip() or "未设置"
        _save_project(current)
        return jsonify({"ok": True, "project": current})
    return jsonify({"ok": True, "project": _load_project()})


# ─── 文件查看/编辑器页面 ─────────────────────────
@app.route("/view/<category>/<filename>")
def view_file(category: str, filename: str):
    if category not in CATEGORIES or not _validate_filename(filename):
        return redirect(url_for("index"))
    content = _read_file(category, filename)
    if content is None:
        return redirect(url_for("index"))
    label = CATEGORIES[category]["label"]
    h1 = _extract_h1(content)
    tree = parse_markdown_tree(content)
    return render_template(
        "editor.html",
        category=category,
        filename=filename,
        content=content,
        tree=tree,
        h1=h1,
        label=label,
    )


# ─── 文件保存（编辑器中 Ctrl+S）─────────────────
@app.route("/save/<category>/<filename>", methods=["POST"])
def save_file(category: str, filename: str):
    if category not in CATEGORIES or not _validate_filename(filename):
        return redirect(url_for("index"))
    content = request.form.get("content", "")
    _write_file(category, filename, content)

    new_name = None
    h1 = _extract_h1(content)
    if h1:
        candidate = _h1_to_filename(h1)
        if candidate != filename:
            if _rename_file(category, filename, candidate):
                new_name = candidate

    target = new_name or filename
    return redirect(url_for("view_file", category=category, filename=target))


# ─── 新建空白文件 ───────────────────────────────
@app.route("/api/new/<category>", methods=["POST"])
def api_new_file(category: str):
    if category not in CATEGORIES:
        return jsonify({"ok": False, "error": "无效分类"}), 400

    data = request.get_json(force=True)
    title = data.get("title", "").strip()
    if not title:
        title = f"未命名_{int(time.time())}"

    filename = _safe_filename(title)
    content = f"# {title}\n\n"
    _write_file(category, filename, content)

    return jsonify({"ok": True, "filename": filename, "category": category})


# ─── 删除文件 ──────────────────────────────────
@app.route("/api/delete/<category>/<filename>", methods=["POST", "DELETE"])
def api_delete_file(category: str, filename: str):
    if category not in CATEGORIES:
        return jsonify({"ok": False, "error": "无效分类"}), 400

    if _delete_file(category, filename):
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "文件不存在"}), 404


# ─── JSON 文件列表 API ──────────────────────────
@app.route("/api/files/<category>")
def api_list_files(category: str):
    if not _validate_category(category):
        return jsonify({"ok": False, "error": "无效分类"}), 400
    files = _list_md(category)
    return jsonify({"ok": True, "files": files})


# ─── JSON 读取文件内容 API ──────────────────────
@app.route("/api/file/<category>/<filename>")
def api_read_file(category: str, filename: str):
    if not _validate_category(category) or not _validate_filename(filename):
        return jsonify({"ok": False, "error": "参数无效"}), 400
    content = _read_file(category, filename)
    if content is None:
        return jsonify({"ok": False, "error": "文件不存在"}), 404
    return jsonify({"ok": True, "content": content})


# ─── JSON 更新文件内容 API ─────────────────────
@app.route("/api/file/<category>/<filename>", methods=["PUT"])
def api_update_file(category: str, filename: str):
    if not _validate_category(category) or not _validate_filename(filename):
        return jsonify({"ok": False, "error": "参数无效"}), 400
    data = request.get_json(force=True)
    content = data.get("content", "")
    _write_file(category, filename, content)
    return jsonify({"ok": True})


# ─── 独立重命名 API ─────────────────────────────
@app.route("/api/rename/<category>", methods=["POST"])
def api_rename_file(category: str):
    if not _validate_category(category):
        return jsonify({"ok": False, "error": "无效分类"}), 400
    data = request.get_json(force=True)
    old_name = data.get("old_name", "")
    new_name = data.get("new_name", "")
    if not old_name or not new_name:
        return jsonify({"ok": False, "error": "请提供 old_name 和 new_name"}), 400
    if not _rename_file(category, old_name, new_name):
        return jsonify({"ok": False, "error": "重命名失败"}), 400
    return jsonify({"ok": True})


# ─── AI 创作（异步，后台线程执行）────────────────
# 流程: POST /api/create 提交任务 → 立刻返回 task_id
#       GET /api/task/<id> 轮询直到 status = "done"
# 任务存储在内存字典 _tasks 中，重启后丢失（用户重试即可）
_tasks: dict[str, dict] = {}
_tasks_lock = threading.Lock()

_TARGET_MAP = {
    "worldview": "world",
    "plot":      "plot",
    "novel":     "chapters",
    "person":    "person",
}


# 后台线程：执行 Agent 创作，完成后写文件并更新任务状态
def _run_create_task(task_id: str, target: str, user_input: str):
    category = _TARGET_MAP.get(target, "world")
    logger.info("task %s start: target=%s category=%s", task_id, target, category)
    try:
        from agent.AgentNode.ManagerAgent.graph import build_manager_graph
        from agent.LLMprovider import LLMTier, get_llm

        _ = get_llm(LLMTier.LOW)

        graph = build_manager_graph()
        result = graph.invoke({"user_input": user_input})
        output = result.get("agent_output", str(result.get("messages", [""])[-1]))
        filename = _safe_filename(user_input)
        _write_file(category, filename, str(output))

        with _tasks_lock:
            _tasks[task_id] = {
                "status": "done",
                "filename": filename,
                "category": category,
            }
        logger.info("task %s done: %s/%s", task_id, category, filename)
    except Exception as e:
        logger.error("task %s failed: %s", task_id, e, exc_info=True)
        filename = _safe_filename(user_input)
        with _tasks_lock:
            _tasks[task_id] = {
                "status": "error",
                "error": f"创作失败: {e}",
            }


# ─── 提交创作任务 ──────────────────────────────
# 立刻返回 task_id，前端轮询 /api/task/<id> 等待完成
@app.route("/api/create", methods=["POST"])
def api_create():
    data = request.get_json(force=True)
    target = data.get("target", "worldview")
    user_input = data.get("user_input", "").strip()

    if not user_input:
        return jsonify({"ok": False, "error": "请输入创作需求"}), 400

    task_id = str(uuid.uuid4())
    with _tasks_lock:
        _tasks[task_id] = {"status": "running"}

    t = threading.Thread(
        target=_run_create_task, args=(task_id, target, user_input), daemon=True
    )
    t.start()

    return jsonify({"ok": True, "task_id": task_id})


# ─── 轮询任务状态 ──────────────────────────────
# status: "running" → 进行中, "done" → 完成
# 完成后返回 filename / category，前端据此跳转到编辑器
@app.route("/api/task/<task_id>")
def api_task_poll(task_id: str):
    with _tasks_lock:
        task = _tasks.get(task_id)
    if not task:
        return jsonify({"ok": False, "error": "任务已过期（服务重启导致）"}), 410
    return jsonify({"ok": True, **task})


# ─── 首页对话助手（异步）────────────────────────
# 自动通过 ManagerAgent 解析用户意图并分发到对应子 Agent
_AGENT_CATEGORY_MAP = {
    "worldview": "world",
    "plot": "plot",
    "novel": "chapters",
    "person": "person",
}


def _run_chat_index_task(task_id: str, message: str):
    logger.info("chat_index task %s start", task_id)
    try:
        from agent.AgentNode.ManagerAgent.graph import build_manager_graph
        from agent.LLMprovider import LLMTier, get_llm

        _ = get_llm(LLMTier.LOW)
        graph = build_manager_graph()
        result = graph.invoke({"user_input": message})

        target_agent = result.get("target_agent", "worldview")
        agent_output = result.get("agent_output", "")
        category = _AGENT_CATEGORY_MAP.get(target_agent, "world")

        filename = _safe_filename(message)
        _write_file(category, filename, str(agent_output))

        with _tasks_lock:
            _tasks[task_id] = {
                "status": "done",
                "filename": filename,
                "category": category,
                "content": str(agent_output),
                "target_agent": target_agent,
            }
        logger.info("chat_index task %s done: %s/%s", task_id, category, filename)
    except Exception as e:
        logger.error("chat_index task %s failed: %s", task_id, e, exc_info=True)
        with _tasks_lock:
            _tasks[task_id] = {"status": "error", "error": str(e)}


@app.route("/api/chat_index", methods=["POST"])
def api_chat_index():
    data = request.get_json(force=True)
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"ok": False, "error": "请输入消息"}), 400

    task_id = str(uuid.uuid4())
    with _tasks_lock:
        _tasks[task_id] = {"status": "running"}

    t = threading.Thread(
        target=_run_chat_index_task, args=(task_id, message), daemon=True
    )
    t.start()

    return jsonify({"ok": True, "task_id": task_id})


# ─── 写作页（智能创作对话页面）───────────────────
@app.route("/write")
def writer_page():
    return render_template("writer.html")


# ─── 写作页聊天 API（同步）─────────────────────
# 与 /api/create 不同，此接口同步等待结果返回（写作页专用）
# 如果输入包含"第N章"，先检查 plot_outline/ 中是否有对应章节梗概
@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(force=True)
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"ok": False, "error": "请输入消息"}), 400

    chapter_match = re.search(r"第(\d+)章", message)
    chapter_num = chapter_match.group(1) if chapter_match else None

    if chapter_num:
        plot_dir = os.path.join(DATA_DIR, CATEGORIES["plot"]["dir"])
        os.makedirs(plot_dir, exist_ok=True)
        try:
            num = int(chapter_num)
        except ValueError:
            return jsonify({"ok": False, "error": "章节编号格式错误"}), 400
        _CN_DIGITS = "零一二三四五六七八九十"
        _CN_UNITS = ["", "十", "百", "千"]
        def _int_to_cn(n):
            if n <= 10:
                return _CN_DIGITS[n]
            parts = []
            i = 0
            while n > 0:
                d = n % 10
                if d != 0:
                    parts.append(_CN_DIGITS[d] + _CN_UNITS[i])
                elif parts and not parts[-1].startswith("零"):
                    parts.append("零")
                n //= 10
                i += 1
            s = "".join(reversed(parts))
            s = s.rstrip("零")
            return s
        cn = _int_to_cn(num)
        files = [f for f in os.listdir(plot_dir) if f.endswith(".md")]
        exists = any(f"第{chapter_num}章" in f or f"第{cn}章" in f for f in files)
        if not exists:
            return jsonify({
                "ok": False,
                "error": f"目的章节梗概尚未存在（第{chapter_num}章），请编写后再进行创作",
            })

    try:
        from agent.AgentNode.ManagerAgent.graph import build_manager_graph
        from agent.LLMprovider import LLMTier, get_llm

        _ = get_llm(LLMTier.LOW)

        graph = build_manager_graph()
        result = graph.invoke({"user_input": message})
        agent_output = result.get("agent_output", "")

        chapter_title = ""
        chapter_content = str(agent_output)
        lines = chapter_content.strip().split("\n", 1)
        if lines[0].startswith("#"):
            chapter_title = lines[0].lstrip("#").strip()
            chapter_body = lines[1] if len(lines) > 1 else ""
        else:
            chapter_title = "未命名章节"
            chapter_body = chapter_content

        full_md = f"# {chapter_title}\n\n{chapter_body}"

        target_agent = result.get("target_agent", "novel")
        save_cat = _AGENT_CATEGORY_MAP.get(target_agent, "chapters")
        filename = _safe_filename(chapter_title)
        _write_file(save_cat, filename, full_md)

        return jsonify({
            "ok": True,
            "title": chapter_title,
            "content": full_md,
            "filename": filename,
            "category": save_cat,
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, threaded=True)
