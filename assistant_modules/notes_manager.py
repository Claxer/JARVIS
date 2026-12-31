from __future__ import annotations

from typing import Any

from memory.database import Database


class NotesManager:
    def __init__(self, database: Database) -> None:
        self.database = database

    def add(self, title: str, content: str) -> int:
        if not title.strip() or not content.strip():
            raise ValueError("A note needs a title and content.")
        with self.database.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO notes(title, content) VALUES (?, ?)", (title.strip(), content.strip())
            )
            return int(cursor.lastrowid)

    def list_all(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM notes ORDER BY updated_at DESC LIMIT ?", (max(1, min(limit, 500)),)
            ).fetchall()
        return [dict(row) for row in rows]

    def delete(self, note_id: int) -> bool:
        with self.database.connect() as connection:
            cursor = connection.execute("DELETE FROM notes WHERE id=?", (note_id,))
        return cursor.rowcount > 0
