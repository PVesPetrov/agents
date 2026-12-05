import asyncio
import json
from pathlib import Path

import pytest
from agents.tool_context import ToolContext

from my_agents.developer import create_developer
from my_agents.report_formatter import build_formatter_input
from orchestrator.run_developer import load_task
from orchestrator.task_store import TaskStore
from schemas.agent_result import DeveloperReport
from schemas.task import AgentTask
from tools.filesystem import (
    create_list_files_tool,
    create_read_file_tool,
    create_write_file_tool,
)


def invoke(tool, arguments):
    serialized = json.dumps(arguments)
    context = ToolContext(
        None,
        tool_name=tool.name,
        tool_arguments=serialized,
        tool_call_id="test-call",
        run_config={},
    )
    return asyncio.run(
        tool.on_invoke_tool._invoke_tool_impl(context, serialized)
    )


def test_list_files_is_exact_and_respects_allowed_paths(tmp_path: Path):
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    (allowed / "nested").mkdir()
    (allowed / "nested" / "visible.txt").write_text("ok")
    (allowed / ".hidden.txt").write_text("hidden")
    (tmp_path / "secret").mkdir()
    (tmp_path / "secret" / "private.txt").write_text("private")

    tool = create_list_files_tool(str(tmp_path), ["allowed"])

    actual = set(invoke(tool, {"path": "."}).splitlines())
    expected = {
        "allowed",
        "allowed/nested",
        "allowed/nested/visible.txt",
    }

    assert actual == expected
    assert "secret" not in actual
    assert "allowed/.hidden.txt" not in actual


def test_list_files_rejects_disallowed_directory(tmp_path: Path):
    (tmp_path / "allowed").mkdir()
    (tmp_path / "secret").mkdir()
    tool = create_list_files_tool(str(tmp_path), ["allowed"])

    with pytest.raises(PermissionError, match="not allowed"):
        invoke(tool, {"path": "secret"})


def test_read_file_is_exact_and_respects_allowed_paths(tmp_path: Path):
    (tmp_path / "allowed").mkdir()
    (tmp_path / "allowed" / "visible.txt").write_text("expected")
    (tmp_path / "secret.txt").write_text("private")
    tool = create_read_file_tool(str(tmp_path), ["allowed"])

    assert invoke(tool, {"path": "allowed/visible.txt"}) == "expected"

    with pytest.raises(PermissionError, match="not allowed"):
        invoke(tool, {"path": "secret.txt"})

    with pytest.raises(PermissionError, match="outside workspace"):
        invoke(tool, {"path": "../secret.txt"})


def test_write_file_writes_allowed_files_only(tmp_path: Path):
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    (tmp_path / "secret").mkdir()
    tool = create_write_file_tool(str(tmp_path), ["allowed"])

    assert invoke(
        tool,
        {"path": "allowed/created.py", "content": "print('hello')\n"},
    ) == "Wrote allowed/created.py"
    assert (allowed / "created.py").read_text() == "print('hello')\n"

    with pytest.raises(PermissionError, match="not allowed"):
        invoke(
            tool,
            {"path": "secret/blocked.py", "content": "private"},
        )

    with pytest.raises(PermissionError, match="outside workspace"):
        invoke(
            tool,
            {"path": "../outside.py", "content": "private"},
        )


def test_developer_exposes_both_required_tools(tmp_path: Path):
    agent = create_developer(str(tmp_path), ["allowed"])

    assert {tool.name for tool in agent.tools} == {
        "list_files",
        "read_file",
        "write_file",
    }
    assert "assigned task" in agent.instructions
    assert "allowed paths" in agent.instructions
    assert "prohibited" in agent.instructions


def test_task_and_report_use_defined_models(tmp_path: Path):
    task = AgentTask(
        task_id="TASK-TEST",
        title="Inspect",
        description="Inspect the workspace.",
        repository="test-repository",
        workspace_path=str(tmp_path),
        allowed_paths=["allowed"],
    )
    restored_task = AgentTask.model_validate_json(task.model_dump_json())
    assert restored_task == task

    report = DeveloperReport.model_validate(
        {
            "task_id": restored_task.task_id,
            "status": "completed",
            "summary": "Inspection completed.",
            "files_changed": [],
            "tests_executed": [],
            "tests_passed": False,
            "known_issues": [],
            "commit_hash": None,
        }
    )
    assert isinstance(report, DeveloperReport)


def test_runner_loads_external_agent_task_json(tmp_path: Path):
    task_path = tmp_path / "task.json"
    task = {
        "task_id": "TASK-EXTERNAL",
        "title": "External task",
        "description": "Use the supplied task.",
        "acceptance_criteria": ["Use external input"],
        "repository": "example",
        "workspace_path": str(tmp_path),
        "allowed_paths": ["allowed"],
        "prohibited_actions": ["Do not inspect forbidden"],
    }
    task_path.write_text(json.dumps(task))

    loaded = load_task(["run_developer.py", str(task_path)])

    assert isinstance(loaded, AgentTask)
    assert loaded.task_id == "TASK-EXTERNAL"
    assert loaded.allowed_paths == ["allowed"]


def test_formatter_input_contains_external_task_and_agent_result():
    actual = build_formatter_input(
        '{"task_id":"TASK-42","description":"Do the assigned work"}',
        "Implemented the requested change.",
        ["read_file({\"path\":\"src/app.py\"}) returned:\nsource"],
    )

    assert '"task_id":"TASK-42"' in actual
    assert "Do the assigned work" in actual
    assert "Implemented the requested change." in actual
    assert "src/app.py" in actual
    assert "forbidden" not in actual


def test_task_store_persists_generic_agent_handoff(tmp_path: Path):
    task = AgentTask(
        task_id="TASK-STORE",
        title="Persist this task",
        description="Test the generic handoff store.",
        repository="example",
        workspace_path=str(tmp_path),
    )
    report = DeveloperReport(
        task_id=task.task_id,
        status="completed",
        summary="Done.",
        files_changed=[],
        tests_executed=[],
        tests_passed=True,
        known_issues=[],
        commit_hash=None,
    )

    store = TaskStore(tmp_path / "runs.sqlite3")
    run_id = store.start("developer", task)
    store.complete(run_id, report)

    saved = store.get(run_id)
    assert saved is not None
    assert saved["task_id"] == task.task_id
    assert saved["agent_name"] == "developer"
    assert saved["status"] == "completed"
    assert store.latest_result(task.task_id) == report.model_dump()
