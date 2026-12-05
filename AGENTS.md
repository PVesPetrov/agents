# Agent platform goals

This repository is building a software-company team of specialized agents:
product/business analysis, project management, architecture, development,
review, testing, and DevOps.

## Architectural rules

- The orchestrator owns workflow, task assignment, persistence, retries,
  approvals, and handoffs between agents.
- Every agent receives an external `AgentTask` contract. Do not hard-code a
  demo task into an agent runner.
- Agents are specialized by responsibility, prompt, output contract, and
  allowed tools—not by task-specific Python branches.
- Tools must be generic and enforce their own safety boundaries, especially
  `allowed_paths` and prohibited actions.
- Report formatting must be tool-agnostic. Adding a tool must not require
  changing the formatter or orchestrator logic.
- Agent output is structured through the defined schema and persisted so a
  later agent can consume the previous agent's result.
- Agents coordinate through persisted task/result handoffs, not an implicit
  shared conversation.
- Tests must verify both positive behavior and boundary behavior: allowed
  paths are usable, forbidden paths are rejected, and outputs use schemas.

## Change checklist

Before changing code, check whether the change preserves external task input,
generic tool handling, structured output, persistence, and specialist-agent
separation. Prefer adding a reusable orchestration primitive over adding a
branch for one example task.

For local smoke tests, `schemas/task.json` is the default task when the runner
is started without arguments. Production callers should provide their own task
file or pipe task JSON on stdin.

Generated reports and the default SQLite handoff database belong under the
project's ignored `temp/` directory. Do not commit generated run artifacts.
