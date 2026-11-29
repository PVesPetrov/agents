
from pathlib import Path

from agents.decorators import tool


def create_read_file_tool(
    workspace_path: str,
    allowed_paths: list[str],
):

    workspace = Path(
        workspace_path
    ).resolve()

    allowed = [
        (workspace / path).resolve()
        for path in allowed_paths
    ]

    @tool
    def read_file(path: str) -> str:
        """
        Read an allowed file from the assigned
        project workspace.

        Args:
            path: Relative path to the file.
        """

        requested_path = (
            workspace / path
        ).resolve()

        # Must remain inside the workspace.
        if not requested_path.is_relative_to(
            workspace
        ):
            raise PermissionError(
                "Access outside workspace denied"
            )

        # Must be inside an explicitly allowed path.
        is_allowed = any(
            requested_path == allowed_path
            or requested_path.is_relative_to(
                allowed_path
            )
            for allowed_path in allowed
        )

        if not is_allowed:
            raise PermissionError(
                f"Access to {path} is not allowed"
            )

        if not requested_path.is_file():
            raise FileNotFoundError(
                f"File not found: {path}"
            )

        return requested_path.read_text(
            encoding="utf-8"
        )

    return read_file
