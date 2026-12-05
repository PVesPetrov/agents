
from pathlib import Path

from agents.decorators import tool


def create_write_file_tool(
    workspace_path: str,
    allowed_paths: list[str],
):
    """Create a tool that writes files only inside allowed workspace paths."""
    workspace = Path(workspace_path).resolve()
    allowed = [
        (workspace / path).resolve()
        for path in allowed_paths
    ]

    def is_allowed(path: Path) -> bool:
        return any(
            path == allowed_path
            or path.is_relative_to(allowed_path)
            for allowed_path in allowed
        )

    @tool
    def write_file(path: str, content: str) -> str:
        """
        Create or replace an allowed text file.

        Parent directories must already exist. The tool never creates
        directories and never follows a path outside the workspace.

        Args:
            path: Relative path to the file.
            content: Complete UTF-8 text content to write.
        """
        requested_path = (workspace / path).resolve()

        print("WRITE_FILE TOOL ENTERED:", repr(path), flush=True)

        if not requested_path.is_relative_to(workspace):
            raise PermissionError(
                "Access outside workspace denied"
            )

        if not is_allowed(requested_path):
            raise PermissionError(
                f"Access to {path} is not allowed"
            )

        if requested_path.exists() and not requested_path.is_file():
            raise IsADirectoryError(
                f"Path is not a file: {path}"
            )

        if not requested_path.parent.is_dir():
            raise FileNotFoundError(
                f"Parent directory not found: {requested_path.parent}"
            )

        requested_path.write_text(content, encoding="utf-8")
        return f"Wrote {path}"

    return write_file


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

        print("READ_FILE TOOL ENTERED:", repr(path), flush=True)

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


def create_list_files_tool(
    workspace_path: str,
    allowed_paths: list[str],
):
    workspace = Path(workspace_path).resolve()

    allowed = [
        (workspace / path).resolve()
        for path in allowed_paths
    ]

    print("LIST_FILES WORKSPACE:", workspace)
    print("LIST_FILES ALLOWED:", allowed)

    def is_allowed(path: Path) -> bool:
        return any(
            path == allowed_path
            or path.is_relative_to(allowed_path)
            for allowed_path in allowed
        )

    @tool
    def list_files(path: str = ".") -> str:
        """
        List actual files and directories in the
        assigned project workspace.

        The listing is restricted to allowed_paths.
        Hidden files and directories are excluded.

        Args:
            path: Relative directory to inspect.
                Defaults to the workspace root.
        """

        print(
            "LIST_FILES TOOL ENTERED:",
            repr(path),
            flush=True,
        )
        requested_path = (workspace / path).resolve()

        # Reject paths outside the workspace.
        if not requested_path.is_relative_to(workspace):
            raise PermissionError(
                "Access outside workspace denied"
            )

        # The workspace root may be listed, but
        # individual contents remain restricted.
        if requested_path != workspace:
            if not is_allowed(requested_path):
                raise PermissionError(
                    f"Access to {path} is not allowed"
                )

        if not requested_path.is_dir():
            raise NotADirectoryError(
                f"Directory not found: {path}"
            )

        results: list[str] = []

        # Listing the root shows only the allowed
        # paths. Listing an allowed directory
        # shows its contents recursively.
        if requested_path == workspace:
            search_roots = allowed
        else:
            search_roots = [requested_path]

        for search_root in search_roots:
            if not search_root.exists():
                continue

            if not search_root.is_relative_to(workspace):
                continue

            if search_root.is_file():
                results.append(
                    str(search_root.relative_to(workspace))
                )
                continue

            if search_root.is_dir():
                results.append(
                    str(search_root.relative_to(workspace))
                )

            for item in search_root.rglob("*"):
                # Do not traverse or report symlinks.
                if item.is_symlink():
                    continue

                # Skip hidden files and directories.
                if any(
                    part.startswith(".")
                    for part in item.relative_to(
                        workspace
                    ).parts
                ):
                    continue

                resolved_item = item.resolve()

                if not resolved_item.is_relative_to(
                    workspace
                ):
                    continue

                if not is_allowed(resolved_item):
                    continue

                results.append(
                    str(item.relative_to(workspace))
                )

        # Remove duplicates and sort.
        results = sorted(set(results))

        if not results:
            return "No files or directories found."

        # Keep the response bounded.
        max_results = 200
        output = results[:max_results]

        response = "\n".join(output)

        if len(results) > max_results:
            response += (
                f"\n... listing truncated at "
                f"{max_results} entries"
            )

        print("LIST_FILES ACTUAL RESULT:", results, flush=True)
        return response

    return list_files
