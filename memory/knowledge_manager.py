from __future__ import annotations

from pathlib import Path
from typing import Any

from memory.database import Database


class KnowledgeManager:
    SUPPORTED_TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".rst", ".py", ".json", ".csv"}

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(self, title: str, content: str, category: str = "General", source_path: str | None = None) -> int:
        title, content = title.strip(), content.strip()
        if not title or not content:
            raise ValueError("A title and non-empty content are required.")
        with self.database.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO knowledge(title, category, content, source_path) VALUES (?, ?, ?, ?)",
                (title, category.strip() or "General", content, source_path),
            )
            entry_id = int(cursor.lastrowid)
        self.database.log_activity("knowledge_added", title)
        return entry_id

    def import_file(self, file_path: Path | str, category: str = "Imported") -> int:
        path = Path(file_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")
        if path.stat().st_size > 5 * 1024 * 1024:
            raise ValueError("Files larger than 5 MB are not supported by the initial importer.")
        if path.suffix.lower() == ".pdf":
            try:
                from pypdf import PdfReader
            except ImportError as error:
                raise RuntimeError("PDF import requires the optional package 'pypdf'.") from error
            reader = PdfReader(str(path))
            content = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        elif path.suffix.lower() in self.SUPPORTED_TEXT_SUFFIXES:
            content = path.read_text(encoding="utf-8", errors="replace")
        else:
            raise ValueError(f"Unsupported file type: {path.suffix}")
        if not content.strip():
            raise ValueError("No readable text was found in this file.")
        return self.add(path.name, content, category, str(path))

    def search(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        term = f"%{query.strip()}%"
        with self.database.connect() as connection:
            rows = connection.execute(
                """SELECT id, title, category, content, source_path, updated_at FROM knowledge
                   WHERE title LIKE ? OR category LIKE ? OR content LIKE ?
                   ORDER BY updated_at DESC LIMIT ?""",
                (term, term, term, max(1, min(limit, 50))),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_all(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT id, title, category, content, source_path, updated_at FROM knowledge ORDER BY updated_at DESC LIMIT ?",
                (max(1, min(limit, 500)),),
            ).fetchall()
        return [dict(row) for row in rows]
