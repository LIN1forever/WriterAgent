# PlotGenerationAgent 的 LangGraph 图定义
# 流程: direction(确定创作方向) → analyze(分析世界观) → output(生成情节) → should_rewrite?
#                                                                           ├─ yes → rewrite(修改)
#                                                                           └─ no  → END

from langgraph.graph import END, StateGraph

from .state import PlotViewState
from .nodes import (
    direction_node,
    analyze_node,
    output_node,
    rewrite_node,
)


def should_rewrite(state: PlotViewState) -> str:
    if state.get("needs_rewrite"):
        return "rewrite"
    return "end"


def build_plot_graph() -> StateGraph:
    builder = StateGraph(PlotViewState)

    builder.add_node("direction", direction_node)
    builder.add_node("analyze", analyze_node)
    builder.add_node("output", output_node)
    builder.add_node("rewrite", rewrite_node)

    builder.set_entry_point("direction")

    builder.add_edge("direction", "analyze")
    builder.add_edge("analyze", "output")
    builder.add_conditional_edges(
        "output",
        should_rewrite,
        {"rewrite": "rewrite", "end": END},
    )
    builder.add_edge("rewrite", "output")

    return builder.compile()
