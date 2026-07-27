from typing import Annotated, Literal, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage


class PlotViewState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

    user_request: str

    world_context: str

    plot_content: str

    needs_rewrite: bool

    rewrite_feedback: str

    status: Literal["directing", "analyzing", "outputting", "rewriting", "completed"]
