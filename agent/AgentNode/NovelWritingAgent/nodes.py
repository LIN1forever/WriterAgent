# NovelWritingAgent 节点函数
# LangGraph 图中的三个节点：load → write → (rewrite → write)
# 可通过修改 _llm() 中的 LLMTier 来切换模型层级

from langchain_core.messages import SystemMessage

from ...LLMprovider import LLMTier, get_llm
from ...tools.markdown_file_tools import read_markdown
from .state import NovelWriteState
from .prompts.novel_write_prompt import WRITE_PROMPT
from .prompts.novel_rewrite_prompt import REWRITE_PROMPT


# 修改此函数可切换写作模型层级（LOW / MID / HIGH / BEM）
def _llm():
    return get_llm(LLMTier.HIGH)


# ─── 加载节点 ──────────────────────────────────
# 读取世界观 (world_building/) 和情节梗概 (plot_outline/) 全部 .md 文件
# 将内容注入 state 供 write_node 使用
def load_node(state: NovelWriteState) -> dict:
    plot_content = read_markdown("plot_outline")
    world_context = read_markdown("world_building")

    return {
        "plot_content": plot_content,
        "world_context": world_context,
        "status": "loading",
    }


# ─── 写作节点 ──────────────────────────────────
# 将用户请求 + 世界观 + 情节梗概填入提示词模板 → 调用 LLM → 拆出标题和正文
def write_node(state: NovelWriteState) -> dict:
    prompt = WRITE_PROMPT.format(
        user_request=state.get("user_request", ""),
        world_context=state.get("world_context", ""),
        plot_content=state.get("plot_content", ""),
    )
    response = _llm().invoke([SystemMessage(content=prompt)])

    content = response.content
    lines = content.strip().split("\n", 1)
    chapter_title = lines[0].replace("#", "").strip() if len(lines) > 0 else ""
    chapter_body = lines[1] if len(lines) > 1 else content

    return {
        "messages": [response],
        "chapter_title": chapter_title,
        "chapter_content": chapter_body,
        "status": "writing",
    }


# ─── 重写节点 ──────────────────────────────────
# 根据 feedback 对已生成的章节进行修改
def rewrite_node(state: NovelWriteState) -> dict:
    feedback = state.get("rewrite_feedback", "")
    prompt = REWRITE_PROMPT.format(
        user_request=state.get("user_request", ""),
        world_context=state.get("world_context", ""),
        plot_content=state.get("plot_content", ""),
        current_chapter=state.get("chapter_content", ""),
        feedback=feedback,
    )
    response = _llm().invoke([SystemMessage(content=prompt)])

    content = response.content
    lines = content.strip().split("\n", 1)
    chapter_title = lines[0].replace("#", "").strip() if len(lines) > 0 else ""
    chapter_body = lines[1] if len(lines) > 1 else content

    return {
        "messages": [response],
        "chapter_title": chapter_title,
        "chapter_content": chapter_body,
        "status": "rewriting",
    }
