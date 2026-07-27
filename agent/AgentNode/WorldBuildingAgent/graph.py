# WorldBuildingAgent 的 LangGraph 图定义
# 流程: analysis(分析需求) → creation(逐个生成各方向) → router(判断是否全部完成)
#                                                         ├─ 未完成 → creation(继续下一个方向)
#                                                         └─ 已完成 → presentation(整理输出) → should_rewrite?
#                                                                                               ├─ yes → rewrite(修改)
#                                                                                               └─ no  → END

from langgraph.graph import END, StateGraph

from .state import WorldViewState
from .nodes import (
    analysis_node,
    creation_node,
    presentation_node,
    rewrite_node,
    router_node,
)


def should_rewrite(state: WorldViewState) -> str:
    if state.get("needs_rewrite"):
        return "rewrite"
    return "end"


def build_worldview_graph() -> StateGraph:
    builder = StateGraph(WorldViewState)

    builder.add_node("analysis", analysis_node)
    builder.add_node("creation", creation_node)
    builder.add_node("router", router_node)
    builder.add_node("presentation", presentation_node)
    builder.add_node("rewrite", rewrite_node)

    builder.set_entry_point("analysis")

    builder.add_edge("analysis", "creation")
    builder.add_edge("creation", "router")
    builder.add_conditional_edges(
        "router",
        lambda s: "presentation" if s["status"] == "presenting" else "creation",
        {"presentation": "presentation", "creation": "creation"},
    )
    builder.add_conditional_edges(
        "presentation",
        should_rewrite,
        {"rewrite": "rewrite", "end": END},
    )
    builder.add_edge("rewrite", "presentation")

    return builder.compile()
