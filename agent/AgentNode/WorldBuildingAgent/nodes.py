# WorldBuildingAgent 节点函数
# 分 6 个方向依次生成世界观：地理 → 历史 → 势力 → 文化 → 魔法 → 科技
# 每个方向生成完毕后由 router 决定进入下一个方向或进入 presentation 汇总

from langchain_core.messages import HumanMessage, SystemMessage

from ...LLMprovider import LLMTier, get_llm
from .state import WorldViewState
from .prompts.worldview_analysis_prompt import ANALYSIS_PROMPT
from .prompts.worldview_creation_prompts import (
    CULTURE_PROMPT,
    FACTIONS_PROMPT,
    GEOGRAPHY_PROMPT,
    HISTORY_PROMPT,
    POWER_SYSTEM_PROMPT,
    TECHNOLOGY_PROMPT,
)
from .prompts.worldview_presentation_prompt import PRESENTATION_PROMPT
from .prompts.worldview_rewrite_prompt import REWRITE_PROMPT
from .prompts.worldview_router_prompt import ROUTER_PROMPT

# 世界观包含的 6 个方向
AVAILABLE_SECTIONS = [
    "geography",
    "history",
    "factions",
    "culture",
    "power_system",
    "technology",
]

SECTION_LABELS = {
    "geography": "地理",
    "history": "历史",
    "factions": "势力组织",
    "culture": "文化风俗",
    "power_system": "战力体系",
    "technology": "科技水平",
}

SECTION_PROMPTS = {
    "geography": GEOGRAPHY_PROMPT,
    "history": HISTORY_PROMPT,
    "factions": FACTIONS_PROMPT,
    "culture": CULTURE_PROMPT,
    "power_system": POWER_SYSTEM_PROMPT,
    "technology": TECHNOLOGY_PROMPT,
}

def _llm():
    return get_llm(LLMTier.MID)


# ─── 需求分析节点 ──────────────────────────────
def analysis_node(state: WorldViewState) -> dict:
    labels = [SECTION_LABELS[s] for s in AVAILABLE_SECTIONS]
    prompt = ANALYSIS_PROMPT.format(
        user_request=state["user_request"],
        available_sections=labels,
    )
    response = _llm().invoke([SystemMessage(content=prompt)])
    first_section = "geography"
    try:
        import json
        parsed = json.loads(response.content)
        if parsed.get("first_section") in AVAILABLE_SECTIONS:
            first_section = parsed["first_section"]
    except (json.JSONDecodeError, AttributeError):
        pass
    return {
        "messages": [response],
        "current_section": first_section,
        "status": "analyzing",
    }


# ─── 单方向生成节点 ────────────────────────────
# 根据 current_section 调用对应 prompt 生成该方向内容
def creation_node(state: WorldViewState) -> dict:
    section = state["current_section"]
    label = SECTION_LABELS.get(section, section)

    existing_context = "\n".join(
        f"## {SECTION_LABELS.get(s, s)}\n{content}\n"
        for s, content in state["section_content"].items()
    )

    system_prompt = SECTION_PROMPTS.get(section, "请根据用户需求构建世界观相关内容。输出格式为 Markdown。")
    user_prompt = (
        f"用户的世界观需求：{state['user_request']}\n\n"
        f"目前已完成的内容：\n{existing_context}\n"
        f"现在请设计【{label}】部分。"
    )

    response = _llm().invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ])

    content = response.content
    completed = state.get("completed_sections", []).copy()
    if section not in completed:
        completed.append(section)

    section_content = state.get("section_content", {}).copy()
    section_content[section] = content

    return {
        "messages": [response],
        "completed_sections": completed,
        "section_content": section_content,
        "status": "creating",
    }


# ─── 路由节点 ──────────────────────────────────
# 判断是否所有方向都已完成：
#   是 → 组装完整文档，进入 presentation
#   否 → LLM 决定下一个要生成的方向
def router_node(state: WorldViewState) -> dict:
    completed = set(state.get("completed_sections", []))
    remaining = [s for s in AVAILABLE_SECTIONS if s not in completed]

    if not remaining:
        full_doc_parts = [
            f"# 世界观设定文档\n\n## 用户需求\n{state['user_request']}\n"
        ]
        for s in AVAILABLE_SECTIONS:
            if s in state["section_content"]:
                full_doc_parts.append(
                    f"## {SECTION_LABELS[s]}\n{state['section_content'][s]}\n"
                )
        full_doc = "\n".join(full_doc_parts)

        return {
            "current_section": "",
            "full_world_document": full_doc,
            "status": "presenting",
        }

    completed_labels = [SECTION_LABELS[s] for s in completed]
    remaining_labels = [SECTION_LABELS[s] for s in remaining]
    prompt = ROUTER_PROMPT.format(
        user_request=state["user_request"],
        completed=completed_labels,
        remaining=remaining_labels,
    )
    response = _llm().invoke([SystemMessage(content=prompt)])

    next_section = response.content.strip().strip('"').strip("'")
    if next_section not in remaining:
        next_section = remaining[0]

    return {
        "current_section": next_section,
        "status": "creating",
    }


# ─── 汇总节点 ──────────────────────────────────
# 将已生成的全部方向内容整理成一份完整文档
def presentation_node(state: WorldViewState) -> dict:
    doc = state.get("full_world_document", "")
    prompt = PRESENTATION_PROMPT.format(document=doc)
    response = _llm().invoke([SystemMessage(content=prompt)])

    return {
        "messages": [response],
        "full_world_document": response.content,
        "status": "presenting",
    }


# ─── 重写节点 ──────────────────────────────────
def rewrite_node(state: WorldViewState) -> dict:
    feedback = state.get("rewrite_feedback", "请根据用户反馈进行修改")
    prompt = REWRITE_PROMPT.format(
        user_request=state["user_request"],
        current_document=state.get("full_world_document", ""),
        feedback=feedback,
    )
    response = _llm().invoke([SystemMessage(content=prompt)])

    return {
        "messages": [response],
        "full_world_document": response.content,
        "status": "rewriting",
    }
