from __future__ import annotations

from typing import Any

from memory.database import Database


class ConversationManager:
    def __init__(self, database: Database) -> None:
        self.database = database

    def create(self, title: str = "New conversation") -> int:
        with self.database.connect() as connection:
            cursor = connection.execute("INSERT INTO conversations(title) VALUES (?)", (title[:100],))
            return int(cursor.lastrowid)

    def ensure_conversation(self, conversation_id: int | None) -> int:
        if conversation_id is not None:
            with self.database.connect() as connection:
                row = connection.execute("SELECT id FROM conversations WHERE id=?", (conversation_id,)).fetchone()
            if row:
                return conversation_id
        return self.create()

    def add_message(self, conversation_id: int, role: str, content: str) -> None:
        if role not in {"user", "assistant", "system"}:
            raise ValueError("Unsupported message role.")
        with self.database.connect() as connection:
            connection.execute(
                "INSERT INTO messages(conversation_id, role, content) VALUES (?, ?, ?)",
                (conversation_id, role, content),
            )
            connection.execute(
                "UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?", (conversation_id,)
            )
            if role == "user":
                connection.execute(
                    "UPDATE conversations SET title=? WHERE id=? AND title='New conversation'",
                    (content.strip().splitlines()[0][:70] or "New conversation", conversation_id),
                )

    def get_messages(self, conversation_id: int, limit: int = 30) -> list[dict[str, str]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """SELECT role, content FROM (
                       SELECT id, role, content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?
                   ) ORDER BY id ASC""",
                (conversation_id, max(1, min(limit, 100))),
            ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in rows]

    def list_conversations(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC LIMIT ?",
                (max(1, min(limit, 200)),),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete(self, conversation_id: int) -> bool:
        with self.database.connect() as connection:
            cursor = connection.execute("DELETE FROM conversations WHERE id=?", (conversation_id,))
        return cursor.rowcount > 0
