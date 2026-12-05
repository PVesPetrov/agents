import asyncio
import argparse
import sys
from pathlib import Path

# --------------------------------------------------
# 1. Locate the project root
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "temp"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from my_agents.developer import create_developer
from orchestrator.task_store import TaskStore
from orchestrator.workflow import run_agent_task
from schemas.task import AgentTask


# --------------------------------------------------
# 2. Run the Developer
# --------------------------------------------------

async def run_task(task: AgentTask, store: TaskStore):
    developer = create_developer(
        workspace_path=task.workspace_path,
        allowed_paths=task.allowed_paths,
    )

    return await run_agent_task(
        agent_name="developer",
        agent=developer,
        task=task,
        store=store,
    )


def load_task(argv: list[str]) -> AgentTask:
    """Load a task from a JSON file or stdin; never invent a task."""
    if len(argv) > 2:
        raise SystemExit("Usage: run_developer.py [task.json|-]")

    if len(argv) == 2 and argv[1] != "-":
        task_input = Path(argv[1]).read_text(encoding="utf-8")
    elif len(argv) == 2 or not sys.stdin.isatty():
        task_input = sys.stdin.read()
    else:
        raise SystemExit(
            "Provide an AgentTask JSON file path or pipe AgentTask JSON on stdin."
        )

    try:
        return AgentTask.model_validate_json(task_input)
    except ValueError as exc:
        raise SystemExit(f"Invalid AgentTask JSON: {exc}") from exc


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("task", nargs="?", help="AgentTask JSON file or - for stdin")
    parser.add_argument(
        "--db",
        default=None,
        help="SQLite database used to persist task and result handoffs",
    )
    parser.add_argument(
        "--output",
        help="Optional path where the final report JSON will be written",
    )
    args = parser.parse_args(sys.argv[1:])
    task_source = args.task or str(ROOT / "schemas" / "task.json")

    task = load_task([sys.argv[0], task_source])
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    database_path = args.db or str(OUTPUT_DIR / "agent_runs.sqlite3")
    report = await run_task(task, TaskStore(database_path))
    report_json = report.model_dump_json(indent=2)
    output_path = Path(args.output) if args.output else OUTPUT_DIR / f"{task.task_id}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_json + "\n", encoding="utf-8")
    print(report_json)


if __name__ == "__main__":
    asyncio.run(main())
