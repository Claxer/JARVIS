from __future__ import annotations

from pathlib import Path

from automation.permission_manager import PermissionManager
from coding.workspace_manager import WorkspaceManager


class CodeReader:
    MAX_FILE_BYTES = 1_000_000

    def __init__(self, permissions: PermissionManager) -> None:
        self.permissions = permissions
        self.workspace = WorkspaceManager(permissions)

    def read(self, relative_path: str) -> str:
        path = self.permissions.validate_path(relative_path, must_exist=True)
        if not path.is_file():
            raise IsADirectoryError(str(path))
        if path.name.lower() in WorkspaceManager.BLOCKED_NAMES or path.suffix.lower() not in WorkspaceManager.ALLOWED_SUFFIXES:
            raise PermissionError("This file type or filename is not allowed for the coding assistant.")
        if path.stat().st_size > self.MAX_FILE_BYTES:
            raise ValueError("This file is larger than the 1 MB preview limit.")
        return path.read_text(encoding="utf-8", errors="replace")
