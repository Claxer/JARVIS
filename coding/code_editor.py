from __future__ import annotations

import difflib
from dataclasses import dataclass

from automation.permission_manager import PermissionManager
from coding.workspace_manager import WorkspaceManager


@dataclass
class FileProposal:
    relative_path: str
    content: str
    diff: str
    is_new_file: bool
    original_content: str


class CodeEditor:
    def __init__(self, permissions: PermissionManager) -> None:
        self.permissions = permissions

    def propose(self, relative_path: str, new_content: str) -> FileProposal:
        path = self.permissions.validate_path(relative_path)
        if path.name.lower() in WorkspaceManager.BLOCKED_NAMES or path.suffix.lower() not in WorkspaceManager.ALLOWED_SUFFIXES:
            raise PermissionError("This file type or filename is not allowed for the coding assistant.")
        if len(new_content.encode("utf-8")) > 1_000_000:
            raise ValueError("File proposals are limited to 1 MB.")
        if path.exists() and not path.is_file():
            raise IsADirectoryError(str(path))
        old_content = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        diff = "".join(difflib.unified_diff(
            old_content.splitlines(keepends=True), new_content.splitlines(keepends=True),
            fromfile=f"before/{relative_path}", tofile=f"after/{relative_path}",
        ))
        return FileProposal(relative_path, new_content, diff or "No content changes detected.", not path.exists(), old_content)

    def apply_approved(self, proposal: FileProposal) -> str:
        path = self.permissions.validate_path(proposal.relative_path)
        if path.exists() and not path.is_file():
            raise IsADirectoryError(str(path))
        if proposal.is_new_file and path.exists():
            raise FileExistsError("The file was created after the proposal. Reload it before proposing again.")
        if not proposal.is_new_file and not path.exists():
            raise FileNotFoundError("The original file no longer exists. Create a new proposal.")
        if not proposal.is_new_file:
            current = path.read_text(encoding="utf-8", errors="replace")
            # Avoid applying stale proposals over edits made since preview.
            if current != proposal.original_content:
                raise RuntimeError("The file changed after this proposal was prepared. Reload it and review a new diff.")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(proposal.content, encoding="utf-8", newline="")
        return f"Saved {proposal.relative_path}."
