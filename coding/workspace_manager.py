from __future__ import annotations

from pathlib import Path

from automation.permission_manager import PermissionManager


class WorkspaceManager:
    ALLOWED_SUFFIXES = {
        ".py", ".pyw", ".js", ".jsx", ".ts", ".tsx", ".java", ".html", ".css", ".scss",
        ".json", ".xml", ".yaml", ".yml", ".toml", ".ini", ".md", ".txt", ".sql", ".sh",
        ".bat", ".ps1", ".gitignore", ".properties", ".gradle", ".m", ".c", ".cpp", ".h", ".hpp",
    }
    BLOCKED_NAMES = {".env", "id_rsa", "id_ed25519", "credentials.json"}

    def __init__(self, permissions: PermissionManager) -> None:
        self.permissions = permissions

    def set_workspace(self, path: Path | str) -> Path:
        root = Path(path).expanduser().resolve()
        if not root.exists() or not root.is_dir():
            raise NotADirectoryError(f"Workspace must be an existing directory: {root}")
        self.permissions.set_workspace(root)
        return root

    def list_files(self, relative_path: str = ".", limit: int = 1000) -> list[Path]:
        directory = self.permissions.validate_path(relative_path, must_exist=True)
        if not directory.is_dir():
            raise NotADirectoryError(str(directory))
        results: list[Path] = []
        for candidate in directory.rglob("*"):
            if any(part in {".git", ".venv", "venv", "node_modules", "__pycache__", ".idea"} for part in candidate.parts):
                continue
            if candidate.is_file() and candidate.suffix.lower() in self.ALLOWED_SUFFIXES and candidate.name.lower() not in self.BLOCKED_NAMES:
                try:
                    self.permissions.validate_path(candidate, must_exist=True)
                except (PermissionError, OSError):
                    continue
                results.append(candidate)
                if len(results) >= max(1, min(limit, 5000)):
                    break
        return sorted(results, key=lambda p: str(p).lower())
