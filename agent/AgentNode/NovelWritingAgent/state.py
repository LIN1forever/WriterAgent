from typing import Annotated, Literal, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage


class NovelWriteState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

    user_request: str

    plot_content: str

    world_context: str

    chapter_title: str

    chapter_content: str

    needs_rewrite: bool

    rewrite_feedback: str

    status: Literal["loading", "writing", "rewriting", "completed"]
