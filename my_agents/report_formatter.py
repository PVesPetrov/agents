import time

"""Shared structured report formatting for tool-using agents."""

from agents import Agent, Runner, ModelSettings
from agents.items import ToolCallItem, ToolCallOutputItem
from agents.extensions.models.litellm_model import LitellmModel
from pydantic import BaseModel

from schemas.agent_result import DeveloperReport


def build_formatter_input(
    task_input: str,
    developer_output: str,
    tool_evidence: list[str],
) -> str:
    """Build generic formatter evidence from one developer run."""
    return (
        "Task:\n"
        f"{task_input}\n\n"
        "Developer final response:\n"
        f"{developer_output}\n\n"
        "Actual tool results:\n"
        + ("\n".join(tool_evidence) if tool_evidence else "None")
    )


def create_report_formatter(output_type: type[BaseModel]) -> Agent:
    """Create a tool-free formatter for any agent result schema."""
    return Agent(
        name="Agent Report Formatter",
        model=LitellmModel(
            model="ollama_chat/qwen3:14b",
            api_key="ollama",
        ),

        model_settings=ModelSettings(
            extra_body={
                "think": False
            }
        ),
        instructions="""
You format an agent's task result into the supplied structured output schema.
Use only the supplied task and tool results. Each tool result is labeled
with the function name and arguments that produced it. Do not claim a tool
ran unless its result is included. Do not invent facts, actions, files,
folders, test results, or completion claims. Preserve uncertainty and
explicit errors in the output model. This agent has no tools and performs
no project actions.
""",
        output_type=output_type,
    )


async def run_agent_with_report(
    agent: Agent,
    task_input: str,
    report_type: type[BaseModel] = DeveloperReport,
) -> BaseModel:
    """Run any task agent and format its evidence into a stable report."""

    start = time.perf_counter()
    inspection = await Runner.run(
        agent,
        task_input,
        max_turns=20,
    )

    print(
        f"DEVELOPER AGENT TIME: "
        f"{time.perf_counter() - start:.2f}s"
    )
    
    calls_by_id = {
        item.raw_item.call_id: (
            f"{item.raw_item.name}({item.raw_item.arguments})"
        )
        for item in inspection.new_items
        if isinstance(item, ToolCallItem)
    }

    tool_evidence: list[str] = []
    for item in inspection.new_items:
        if not isinstance(item, ToolCallOutputItem):
            continue
        call_id = item.raw_item.get("call_id")
        call = calls_by_id.get(call_id, "tool call")
        tool_evidence.append(f"{call} returned:\n{item.output}")

    formatter = create_report_formatter(report_type)
    start = time.perf_counter()
    formatted = await Runner.run(
        formatter,
        build_formatter_input(
            task_input,
            str(inspection.final_output),
            tool_evidence,
        ),
    )

    print(
        f"REPORT FORMATTER TIME: "
        f"{time.perf_counter() - start:.2f}s"
    )

    if not isinstance(formatted.final_output, report_type):
        raise TypeError(
            "Report formatter did not return the requested result model."
        )

    # Preserve substantive artifacts such as generated code, patches, or
    # test logs even when the formatter produces a concise summary.
    agent_output = str(inspection.final_output).strip()
    if agent_output and agent_output not in formatted.final_output.summary:
        formatted.final_output.summary += (
            "\n\nAgent final response:\n"
            + agent_output
        )

    return formatted.final_output
