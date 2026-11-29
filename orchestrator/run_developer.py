import asyncio
# import importlib.util
import sys
from pathlib import Path

from my_agents.developer import create_developer
from agents import Runner

from schemas.task import AgentTask

# --------------------------------------------------
# 1. Locate the project root
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# --------------------------------------------------
# 2. Load our project Developer agent
# --------------------------------------------------


# developer_file = ROOT / "agents" / "developer.py"

# spec = importlib.util.spec_from_file_location(
#     "project_developer",
#     developer_file,
# )

# developer_module = importlib.util.module_from_spec(
#     spec
# )

# sys.modules["project_developer"] = developer_module

# spec.loader.exec_module(developer_module)

# create_developer = (
#     developer_module.create_developer
# )


# --------------------------------------------------
# 3. Run the Developer
# --------------------------------------------------

async def main():

    task = AgentTask(
        task_id="TASK-001",

        title="Inspect the project",

        description=(
            "Inspect the project structure and "
            "identify its main components."
        ),

        acceptance_criteria=[
            "Identify the main project folders",
            "Identify the main Python modules",
            "Identify the test directories",
            "Identify the project entry point",
        ],

        repository="agent-platform",

        workspace_path=str(ROOT),

        allowed_paths=[
            "README.md",
            "pyproject.toml",
            "agents",
            "schemas",
            "tools",
            "orchestrator",
        ],

        prohibited_actions=[
            "Do not modify files",
            "Do not execute shell commands",
            "Do not install packages",
        ],
    )

    developer = create_developer(
        workspace_path=task.workspace_path,
        allowed_paths=task.allowed_paths,
    )

    result = await Runner.run(
        developer,
        task.model_dump_json(),
    )

    report = result.final_output

    print(
        report.model_dump_json(indent=2)
    )


if __name__ == "__main__":
    asyncio.run(main())
