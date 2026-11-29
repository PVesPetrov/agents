
from pydantic import BaseModel, Field


class AgentTask(BaseModel):
    """
    Defines the task assigned to an agent.
    """

    task_id: str

    title: str

    description: str

    acceptance_criteria: list[str] = Field(
        default_factory=list
    )

    repository: str

    workspace_path: str

    allowed_paths: list[str] = Field(
        default_factory=list
    )

    prohibited_actions: list[str] = Field(
        default_factory=list
    )
