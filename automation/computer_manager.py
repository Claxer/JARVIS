from __future__ import annotations

import platform
from pathlib import Path
from typing import Any

import psutil

from automation.permission_manager import PermissionManager


class ComputerManager:
    def __init__(self, permissions: PermissionManager) -> None:
        self.permissions = permissions

    def system_information(self) -> dict[str, Any]:
        memory = psutil.virtual_memory()
        return {
            "operating_system": f"{platform.system()} {platform.release()}",
            "machine": platform.machine(),
            "processor": platform.processor() or "Not reported",
            "python": platform.python_version(),
            "memory_total_gb": round(memory.total / (1024 ** 3), 2),
            "memory_used_percent": memory.percent,
        }

    def list_workspace_files(self, relative_path: str = ".", limit: int = 200) -> list[dict[str, Any]]:
        directory = self.permissions.validate_path(relative_path, must_exist=True)
        if not directory.is_dir():
            raise NotADirectoryError(f"Not a directory: {relative_path}")
        items: list[dict[str, Any]] = []
        for child in sorted(directory.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower())):
            try:
                safe_child = self.permissions.validate_path(child, must_exist=True)
            except (PermissionError, OSError):
                continue
            if child.name.startswith("."):
                continue
            items.append({"name": child.name, "is_directory": child.is_dir(), "size": child.stat().st_size if child.is_file() else None})
            if len(items) >= max(1, min(limit, 500)):
                break
        return items

    def open_workspace_directory(self, relative_path: str = ".") -> str:
        path = self.permissions.validate_path(relative_path, must_exist=True)
        if not path.is_dir():
            raise NotADirectoryError(str(path))
        if __import__("os").name != "nt":
            raise OSError("Opening directories through the desktop is supported on Windows.")
        __import__("os").startfile(str(path))
        return f"Opened {path.name or path}."
