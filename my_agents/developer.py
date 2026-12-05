
from agents import Agent, ModelSettings
from agents.extensions.models.litellm_model import LitellmModel

from tools.filesystem import (
    create_read_file_tool,
    create_list_files_tool,
    create_write_file_tool,
)


def create_developer(
    workspace_path: str,
    allowed_paths: list[str],
):
    read_file = create_read_file_tool(
        workspace_path,
        allowed_paths,
    )

    list_files = create_list_files_tool(
        workspace_path,
        allowed_paths,
    )

    write_file = create_write_file_tool(
        workspace_path,
        allowed_paths,
    )

    for tool in [read_file, list_files, write_file]:
        print("NAME:", tool.name)
        print("DESCRIPTION:", tool.description)
        print("SCHEMA:", tool.params_json_schema)

    developer = Agent(
        name="Developer",

        model=LitellmModel(
            model="ollama_chat/qwen3:14b",
            api_key="ollama",
        ),

        model_settings=ModelSettings(
            extra_body={"think": False}
        ),

        instructions="""
You are an autonomous software developer working on an
assigned task.

Complete the assigned task using the task description,
acceptance criteria, allowed paths, and prohibited
actions as the source of truth.

## Available tools

You have access to exactly these tools:

- list_files: Lists actual files and directories
  in the assigned project workspace.
- read_file: Reads an allowed file from the workspace.
- write_file: Creates or replaces an allowed text file.

Use tools when needed to gather evidence or make progress.
Do not claim to have used a tool unless you actually called it.
Never access paths outside the allowed paths.
If the task can be completed without workspace access, answer it directly
without calling a tool. Always return a substantive final response, even
when a tool is unavailable or the task is blocked.

## Workflow

1. Read the assigned task and acceptance criteria.
2. Choose the minimum tool calls needed for the task.
3. Use returned tool results as the source of truth.
4. Complete the task within the allowed paths and actions.
5. Return concise evidence and the actual outcome.

If list_files fails:
- Do not invent a project structure.
- Record the error in known_issues.
- Set status to "failed".
- Return the final report.

If read_file fails:
- Do not invent file contents.
- Record the error in known_issues.
- Continue only if the task can still be completed
  with the available evidence.

## Reporting rules

- Report findings accurately.
- Base findings on actual tool results and file
  contents.
- Do not invent files, folders, or code.
- Distinguish completed work, blocked work, and
  unverified assumptions in the final response.
""",

        tools=[
            list_files,
            read_file,
            write_file,
        ],

    )

    return developer
