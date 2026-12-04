import time

"""Shared structured report formatting for tool-using agents."""

from agents import Agent, Runner, ModelSettings
from agents.items import ToolCallItem, ToolCallOutputItem
from agents.extensions.models.litellm_model import LitellmModel

from schemas.agent_result import DeveloperReport


def create_developer_report_formatter() -> Agent:
    """Create a tool-free agent that formats evidence as DeveloperReport."""
    return Agent(
        name="Developer Report Formatter",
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
You format project inspection evidence as a DeveloperReport.
Use only the supplied task and tool results. Each tool result is labeled
with the function name and arguments that produced it. Do not claim a tool
ran unless its result is included. Do not infer file contents from names.
Treat explicit tool errors as errors; do not describe them as successful
reads. If the listing does not contain a path, report that it was not listed.
When evidence is insufficient to meet an acceptance criterion, state that
in known_issues. This agent has no tools and performs no project actions.
Set files_changed and tests_executed to empty lists, tests_passed to false,
and commit_hash to null.
""",
        output_type=DeveloperReport,
    )


async def run_with_developer_report(
    agent: Agent,
    task_input: str,
) -> DeveloperReport:
    """Run a tool-using agent, then format its actual tool evidence."""

    start = time.perf_counter()
    inspection = await Runner.run(agent, task_input)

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

    if not tool_evidence:
        raise RuntimeError(
            "Agent inspection completed without any tool results; "
            "refusing to format an unsupported report."
        )

    formatter = create_developer_report_formatter()
    start = time.perf_counter()
    formatted = await Runner.run(
        formatter,
        "Task:\n"
        f"{task_input}\n\n"
        "Actual tool results:\n"
        + "\n".join(tool_evidence),
    )

    print(
        f"REPORT FORMATTER TIME: "
        f"{time.perf_counter() - start:.2f}s"
    )

    if not isinstance(formatted.final_output, DeveloperReport):
        raise TypeError("Report formatter did not return a DeveloperReport.")

    return formatted.final_output
