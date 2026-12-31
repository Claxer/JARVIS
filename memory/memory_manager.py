from __future__ import annotations

from typing import Any

from memory.database import Database


class MemoryManager:
    def __init__(self, database: Database) -> None:
        self.database = database

    def save(self, key: str, value: str, category: str = "General") -> int:
        key, value, category = key.strip(), value.strip(), category.strip() or "General"
        if not key or not value:
            raise ValueError("Both memory name and information are required.")
        with self.database.connect() as connection:
            connection.execute(
                """INSERT INTO memories(category, key, value) VALUES (?, ?, ?)
                   ON CONFLICT(category, key) DO UPDATE SET
                   value=excluded.value, updated_at=CURRENT_TIMESTAMP""",
                (category, key, value),
            )
            row = connection.execute(
                "SELECT id FROM memories WHERE category=? AND key=?", (category, key)
            ).fetchone()
            memory_id = int(row["id"])
        self.database.log_activity("memory_saved", f"{category}: {key}")
        return memory_id

    def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        term = f"%{query.strip()}%"
        with self.database.connect() as connection:
            rows = connection.execute(
                """SELECT id, category, key, value, created_at, updated_at FROM memories
                   WHERE key LIKE ? OR value LIKE ? OR category LIKE ?
                   ORDER BY updated_at DESC LIMIT ?""",
                (term, term, term, max(1, min(limit, 100))),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_all(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM memories ORDER BY updated_at DESC LIMIT ?", (max(1, min(limit, 500)),)
            ).fetchall()
        return [dict(row) for row in rows]

    def update(self, memory_id: int, key: str, value: str, category: str) -> bool:
        if not key.strip() or not value.strip():
            raise ValueError("Both memory name and information are required.")
        with self.database.connect() as connection:
            cursor = connection.execute(
                """UPDATE memories SET key=?, value=?, category=?, updated_at=CURRENT_TIMESTAMP
                   WHERE id=?""",
                (key.strip(), value.strip(), category.strip() or "General", memory_id),
            )
        return cursor.rowcount > 0

    def delete(self, memory_id: int) -> bool:
        with self.database.connect() as connection:
            cursor = connection.execute("DELETE FROM memories WHERE id=?", (memory_id,))
        if cursor.rowcount:
            self.database.log_activity("memory_deleted", f"Memory ID {memory_id}")
        return cursor.rowcount > 0
