from __future__ import annotations

from typing import Any

from memory.database import Database


class TaskManager:
    def __init__(self, database: Database) -> None:
        self.database = database

    def add(self, title: str) -> int:
        if not title.strip():
            raise ValueError("Task title cannot be empty.")
        with self.database.connect() as connection:
            cursor = connection.execute("INSERT INTO tasks(title) VALUES (?)", (title.strip(),))
            return int(cursor.lastrowid)

    def list_all(self) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute("SELECT * FROM tasks ORDER BY completed, id DESC").fetchall()
        return [dict(row) for row in rows]

    def set_completed(self, task_id: int, completed: bool) -> bool:
        with self.database.connect() as connection:
            cursor = connection.execute("UPDATE tasks SET completed=? WHERE id=?", (int(completed), task_id))
        return cursor.rowcount > 0

    def delete(self, task_id: int) -> bool:
        with self.database.connect() as connection:
            cursor = connection.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        return cursor.rowcount > 0
