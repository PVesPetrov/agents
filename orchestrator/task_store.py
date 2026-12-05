"""Durable task and agent-result storage for orchestrator handoffs."""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from schemas.task import AgentTask


class TaskStore:
    """Persist task contracts and structured agent results in SQLite."""

    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_runs (
                    run_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    task_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result_json TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def start(self, agent_name: str, task: AgentTask) -> str:
        run_id = str(uuid.uuid4())
        timestamp = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO agent_runs
                (run_id, task_id, agent_name, task_json, status,
                 created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    task.task_id,
                    agent_name,
                    task.model_dump_json(),
                    "running",
                    timestamp,
                    timestamp,
                ),
            )
        return run_id

    def complete(self, run_id: str, result: BaseModel) -> None:
        self._update(
            run_id,
            status="completed",
            result_json=result.model_dump_json(),
            error=None,
        )

    def fail(self, run_id: str, error: Exception) -> None:
        self._update(run_id, status="failed", error=str(error))

    def _update(self, run_id: str, **values: Any) -> None:
        values["updated_at"] = datetime.now(timezone.utc).isoformat()
        assignments = ", ".join(f"{key} = ?" for key in values)
        with self._connect() as connection:
            connection.execute(
                f"UPDATE agent_runs SET {assignments} WHERE run_id = ?",
                (*values.values(), run_id),
            )

    def get(self, run_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM agent_runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
        return dict(row) if row else None

    def latest_result(self, task_id: str) -> dict[str, Any] | None:
        """Return the latest persisted result payload for a task as JSON data."""
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT result_json FROM agent_runs
                WHERE task_id = ? AND result_json IS NOT NULL
                ORDER BY updated_at DESC LIMIT 1
                """,
                (task_id,),
            ).fetchone()
        if not row:
            return None
        return json.loads(row["result_json"])
