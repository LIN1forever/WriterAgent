# PlotGenerationAgent 节点函数
# 流程: direction(确定方向) → analyze(结合世界观分析) → output(输出情节) → rewrite(重写)

from langchain_core.messages import SystemMessage

from ...LLMprovider import LLMTier, get_llm
from .state import PlotViewState
from .prompts.plot_direction_prompt import DIRECTION_PROMPT
from .prompts.plot_analyze_prompt import ANALYZE_PROMPT
from .prompts.plot_output_prompt import OUTPUT_PROMPT
from .prompts.plot_rewrite_prompt import REWRITE_PROMPT


def _llm():
    return get_llm(LLMTier.MID)


# ─── 方向节点 ──────────────────────────────────
# 根据用户请求确定情节创作方向
def direction_node(state: PlotViewState) -> dict:
    world_context = state.get("world_context", "")
    if not world_context:
        try:
            from ...tools.markdown_file_tools import read_markdown
            world_context = read_markdown("world_building")
        except Exception:
            world_context = "暂未提供世界观设定"
    prompt = DIRECTION_PROMPT.format(user_request=state["user_request"])
    response = _llm().invoke([SystemMessage(content=prompt)])
    return {
        "messages": [response],
        "world_context": world_context,
        "status": "directing",
    }


# ─── 分析节点 ──────────────────────────────────
# 结合世界观设定对创作方向进行深入分析
def analyze_node(state: PlotViewState) -> dict:
    last_msg = state["messages"][-1].content if state.get("messages") else ""
    direction_text = last_msg if last_msg else state["user_request"]

    prompt = ANALYZE_PROMPT.format(
        world_context=state.get("world_context", "暂未提供世界观设定"),
        direction=direction_text,
    )
    response = _llm().invoke([SystemMessage(content=prompt)])
    return {
        "messages": [response],
        "status": "analyzing",
    }


# ─── 输出节点 ──────────────────────────────────
# 根据方向和分析结果生成最终情节内容
def output_node(state: PlotViewState) -> dict:
    msgs = state.get("messages", [])
    direction = msgs[-2].content if len(msgs) >= 2 else state["user_request"]
    analysis = msgs[-1].content if msgs else ""

    prompt = OUTPUT_PROMPT.format(direction=direction, analysis=analysis)
    response = _llm().invoke([SystemMessage(content=prompt)])

    return {
        "messages": [response],
        "plot_content": response.content,
        "status": "outputting",
    }


# ─── 重写节点 ──────────────────────────────────
def rewrite_node(state: PlotViewState) -> dict:
    feedback = state.get("rewrite_feedback", "")
    msgs = state.get("messages", [])
    direction = msgs[0].content if msgs else state["user_request"]

    prompt = REWRITE_PROMPT.format(
        direction=direction,
        current_plot=state.get("plot_content", ""),
        feedback=feedback,
    )
    response = _llm().invoke([SystemMessage(content=prompt)])

    return {
        "messages": [response],
        "plot_content": response.content,
        "status": "rewriting",
    }
