# ManagerAgent 的 LangGraph 图定义
# 流程: analysis(LLM解析意图) → dispatch(分发到子 Agent) → END
from langgraph.graph import END, StateGraph

from .state import ManagerState
from .nodes import analysis_node, dispatch_node


def build_manager_graph() -> StateGraph:
    builder = StateGraph(ManagerState)

    builder.add_node("analysis", analysis_node)
    builder.add_node("dispatch", dispatch_node)

    builder.set_entry_point("analysis")

    builder.add_edge("analysis", "dispatch")
    builder.add_edge("dispatch", END)

    return builder.compile()
