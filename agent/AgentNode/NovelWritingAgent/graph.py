# NovelWritingAgent 的 LangGraph 图定义
# 流程: load(加载设定) → write(生成) → should_rewrite?(条件判断)
#                                        ├─ yes → rewrite(修改)
#                                        └─ no  → END

from langgraph.graph import END, StateGraph

from .state import NovelWriteState
from .nodes import load_node, write_node, rewrite_node


def should_rewrite(state: NovelWriteState) -> str:
    """条件边: 若 state.needs_rewrite 为 True 则走 rewrite 节点"""
    if state.get("needs_rewrite"):
        return "rewrite"
    return "end"


def build_novel_graph() -> StateGraph:
    """构建并编译写作 Agent 图"""
    builder = StateGraph(NovelWriteState)

    builder.add_node("load", load_node)
    builder.add_node("write", write_node)
    builder.add_node("rewrite", rewrite_node)

    builder.set_entry_point("load")

    builder.add_edge("load", "write")
    builder.add_conditional_edges(
        "write",
        should_rewrite,
        {"rewrite": "rewrite", "end": END},
    )
    builder.add_edge("rewrite", "write")

    return builder.compile()
