from __future__ import annotations

from pathlib import Path


class PermissionManager:
    """Validates workspace boundaries; UI confirmation is required before write methods run."""

    def __init__(self, workspace: Path | None = None) -> None:
        self.workspace = workspace.resolve() if workspace else None

    def set_workspace(self, workspace: Path | str | None) -> None:
        self.workspace = Path(workspace).expanduser().resolve() if workspace else None

    def require_workspace(self) -> Path:
        if self.workspace is None:
            raise PermissionError("Choose an authorized workspace before using coding tools.")
        if not self.workspace.exists() or not self.workspace.is_dir():
            raise PermissionError("The authorized workspace no longer exists or is not a directory.")
        return self.workspace

    def validate_path(self, candidate: Path | str, must_exist: bool = False) -> Path:
        root = self.require_workspace()
        path = Path(candidate)
        if not path.is_absolute():
            path = root / path
        resolved = path.resolve(strict=must_exist)
        try:
            resolved.relative_to(root)
        except ValueError as error:
            raise PermissionError("This path is outside the authorized workspace.") from error
        if must_exist and not resolved.exists():
            raise FileNotFoundError(f"Path not found: {resolved}")
        return resolved
