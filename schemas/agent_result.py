
from typing import Literal
from pydantic import BaseModel


class DeveloperReport(BaseModel):
    """
    Structured report returned by the Developer agent.
    """

    task_id: str

    status: Literal["completed", "failed", "in_progress"]

    summary: str

    files_changed: list[str]

    tests_executed: list[str]

    tests_passed: bool

    known_issues: list[str]

    commit_hash: str | None = None
