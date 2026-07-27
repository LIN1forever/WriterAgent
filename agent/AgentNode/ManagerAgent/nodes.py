# ManagerAgent 节点函数
# 入口节点：analysis 用 LLM 解析用户意图 → 决定 target_agent 和展开后的请求
# 调度节点：dispatch 根据 target_agent 调用具体的子 Agent 图

import json
import re
from langchain_core.messages import SystemMessage

from ...LLMprovider import LLMTier, get_llm
from .state import ManagerState
from .prompts.manager_analysis_prompt import ANALYSIS_PROMPT

from ..WorldBuildingAgent.graph import build_worldview_graph
from ..PlotGenerationAgent.graph import build_plot_graph
from ..NovelWritingAgent.graph import build_novel_graph


# 修改此函数可切换意图解析使用的模型层级
def _llm():
    return get_llm(LLMTier.HIGH)


# 从 LLM 输出中提取 JSON，失败时返回兜底值
def _parse_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return {"target_agent": "worldview", "expanded_request": text, "reasoning": ""}


# 子 Agent 图缓存（避免重复构建）
_worldview_graph = None
_plot_graph = None
_novel_graph = None


def _get_worldview_graph():
    global _worldview_graph
    if _worldview_graph is None:
        _worldview_graph = build_worldview_graph()
    return _worldview_graph


def _get_plot_graph():
    global _plot_graph
    if _plot_graph is None:
        _plot_graph = build_plot_graph()
    return _plot_graph


def _get_novel_graph():
    global _novel_graph
    if _novel_graph is None:
        _novel_graph = build_novel_graph()
    return _novel_graph


# ─── 意图分析节点 ──────────────────────────────
# LLM 根据用户输入决定 target_agent: worldview / plot / novel
# 并生成 expanded_request（展开后的详细需求）
def analysis_node(state: ManagerState) -> dict:
    prompt = ANALYSIS_PROMPT.format(user_input=state["user_input"])
    response = _llm().invoke([SystemMessage(content=prompt)])

    parsed = _parse_json(response.content)

    return {
        "messages": [response],
        "expanded_request": parsed.get("expanded_request", state["user_input"]),
        "target_agent": parsed.get("target_agent", "worldview"),
        "status": "analyzing",
    }


# ─── 任务分发节点 ──────────────────────────────
# 根据 target_agent 调用对应的子 Agent 图，并提取输出
def dispatch_node(state: ManagerState) -> dict:
    target = state["target_agent"]
    expanded = state["expanded_request"]

    if target == "worldview":
        graph = _get_worldview_graph()
        result = graph.invoke({"user_request": expanded})
        output = result.get("full_world_document", result.get("messages", [""])[-1])

    elif target == "plot":
        graph = _get_plot_graph()
        result = graph.invoke({"user_request": expanded})
        output = result.get("plot_content", result.get("messages", [""])[-1])

    elif target == "novel":
        graph = _get_novel_graph()
        result = graph.invoke({"user_request": expanded})
        output = result.get("chapter_content", result.get("messages", [""])[-1])

    else:
        output = f"未知目标 Agent: {target}"

    output_str = str(output) if not isinstance(output, str) else output

    return {
        "agent_output": output_str,
        "status": "dispatching",
    }
