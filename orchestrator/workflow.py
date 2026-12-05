"""Generic orchestration primitives shared by all specialist agents."""

from agents import Agent
from pydantic import BaseModel

from my_agents.report_formatter import run_agent_with_report
from schemas.agent_result import DeveloperReport
from schemas.task import AgentTask
from orchestrator.task_store import TaskStore


async def run_agent_task(
    agent_name: str,
    agent: Agent,
    task: AgentTask,
    store: TaskStore,
    report_type: type[BaseModel] = DeveloperReport,
) -> BaseModel:
    """Give a task to an agent, format its result, and persist the handoff."""
    run_id = store.start(agent_name, task)
    try:
        result = await run_agent_with_report(
            agent,
            task.model_dump_json(),
            report_type=report_type,
        )
    except Exception as error:
        store.fail(run_id, error)
        raise

    store.complete(run_id, result)
    return result
