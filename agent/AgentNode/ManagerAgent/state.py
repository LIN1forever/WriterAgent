from typing import Annotated, Literal, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage


class ManagerState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

    user_input: str

    expanded_request: str

    target_agent: Literal["worldview", "plot", "novel", ""]

    agent_output: str

    status: Literal["analyzing", "routing", "dispatching", "completed"]
