from typing import Annotated, Literal, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage


class WorldViewState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]

    user_request: str

    current_section: Literal["geography", "history", "factions", "culture", "power_system", "technology", ""]

    completed_sections: list[str]

    section_content: dict[str, str]

    full_world_document: str

    iteration_count: int

    needs_rewrite: bool

    rewrite_feedback: str

    status: Literal["analyzing", "creating", "presenting", "rewriting", "completed"]
