
from agents import Agent, ModelSettings
from agents.extensions.models.litellm_model import LitellmModel

from tools.filesystem import (
    create_read_file_tool,
    create_list_files_tool,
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

    for tool in [read_file, list_files]:
        print("NAME:", tool.name)
        print("DESCRIPTION:", tool.description)
        print("SCHEMA:", tool.params_json_schema)

    # Keep the tool-using agent's final response as plain text. Ollama's
    # Qwen tool-calling path skips function calls when a JSON response schema
    # is sent in the same request.
    developer = Agent(
        name="Developer",

        model=LitellmModel(
            model="ollama_chat/qwen3:14b",
            api_key="ollama",
        ),

        model_settings=ModelSettings(
            tool_choice="list_files",
            extra_body={
              "think": False
            }
        ),

        instructions="""
You are a software developer inspecting an existing
software project.

Your responsibility is to inspect the project and
send evidence-based findings to the report formatter.

## Available tools

You have access to exactly these tools:

- list_files: Lists actual files and directories
  in the assigned project workspace.
- read_file: Reads an allowed file from the workspace.

You must use these tools to inspect the project.
Do not claim to have used a tool unless you actually
called it.

## Workflow

1. Read the assigned task and acceptance criteria.
2. Call list_files(".") exactly once to discover
   the actual project structure.
3. Use the returned listing as the source of truth
   for paths and filenames.
4. Identify relevant files based on the task.
5. Use read_file to inspect relevant files.
6. Inspect enough files to address the acceptance
   criteria.
7. Return concise findings for the report formatter.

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

## Read-only restrictions

You are operating in read-only mode.

You must not:
- Modify, create, or delete files.
- Execute shell commands.
- Install packages.
- Commit code.
- Create pull requests.
- Deploy applications.

## Reporting rules

- Report findings accurately.
- Do not claim that files were modified.
- Set files_changed to an empty list.
- Set commit_hash to null.
- Set tests_executed to an empty list.
- Set tests_passed to false because tests are not
  executed in this task.
- Do not claim that tests passed.
- Base findings on actual tool results and file
  contents.
- Do not invent files, folders, or code.
- Do not assume the project structure from previous
  conversations or earlier versions.

## Project inspection

- Use list_files(".") before reading files.
- Inspect README.md if it appears in the listing.
- Inspect project.toml if it appears in the listing.
- Inspect other relevant configuration files only
  if they appear in the listing.
- Identify Python modules from the actual listing.
- Identify test directories only when confirmed
  by the listing.
- Identify the entry point only when explicit
  evidence is found in configuration or documentation.
- If the entry point cannot be confirmed, report
  "Not confirmed".

Do not infer the purpose of a module from its name
alone.

## Completion rules

When the acceptance criteria have been addressed,
return concise findings for the report formatter.

Set status to "completed" when the task is complete.

Set status to "failed" only when a limitation
prevents you from completing the task.

Do not return an intermediate progress update
as your final answer.

Do not set status to "in_progress" as the final
result of a completed run.

The summary must contain actual findings from
the files you inspected, not a description of
what you intend to do.
""",

        tools=[
            list_files,
            read_file,
        ],

    )

    return developer
