from __future__ import annotations

from typing import Any

from memory.database import Database


class ConversationManager:
    DEFAULT_MESSAGE_LIMIT = 30
    MAX_MESSAGE_LIMIT = 100
    DEFAULT_CONVERSATION_LIMIT = 50
    MAX_CONVERSATION_LIMIT = 200

    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def _validate_conversation_id(conversation_id: int) -> None:
        if isinstance(conversation_id, bool) or not isinstance(conversation_id, int):
            raise ValueError("Conversation ID must be an integer.")
        if conversation_id <= 0:
            raise ValueError("Conversation ID must be positive.")

    @staticmethod
    def _validate_limit(limit: int, maximum: int) -> int:
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("Limit must be an integer.")
        if limit < 1:
            raise ValueError("Limit must be at least 1.")
        return min(limit, maximum)

    @staticmethod
    def _generate_title(content: str) -> str:
        title = " ".join(content.strip().split())
        if not title:
            return "New conversation"
        return title[:70]

    def create(self, title: str = "New conversation") -> int:
        if not isinstance(title, str):
            raise ValueError("Conversation title must be text.")

        cleaned_title = " ".join(title.strip().split())[:100]
        if not cleaned_title:
            cleaned_title = "New conversation"

        with self.database.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO conversations(title) VALUES (?)",
                (cleaned_title,),
            )
            return int(cursor.lastrowid)

    def ensure_conversation(self, conversation_id: int | None) -> int:
        if conversation_id is not None:
            self._validate_conversation_id(conversation_id)

            with self.database.connect() as connection:
                row = connection.execute(
                    "SELECT id FROM conversations WHERE id = ?",
                    (conversation_id,),
                ).fetchone()

            if row:
                return conversation_id

        return self.create()

    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
    ) -> int:
        self._validate_conversation_id(conversation_id)

        if role not in {"user", "assistant", "system"}:
            raise ValueError("Unsupported message role.")

        if not isinstance(content, str):
            raise ValueError("Message content must be text.")

        cleaned_content = content.strip()
        if not cleaned_content:
            raise ValueError("Message content cannot be empty.")

        with self.database.connect() as connection:
            conversation = connection.execute(
                "SELECT id FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            if conversation is None:
                raise ValueError("Conversation does not exist.")

            cursor = connection.execute(
                """
                INSERT INTO messages(conversation_id, role, content)
                VALUES (?, ?, ?)
                """,
                (conversation_id, role, cleaned_content),
            )

            connection.execute(
                """
                UPDATE conversations
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (conversation_id,),
            )

            if role == "user":
                connection.execute(
                    """
                    UPDATE conversations
                    SET title = ?
                    WHERE id = ? AND title = 'New conversation'
                    """,
                    (self._generate_title(cleaned_content), conversation_id),
                )

            return int(cursor.lastrowid)

    def get_messages(
        self,
        conversation_id: int,
        limit: int = DEFAULT_MESSAGE_LIMIT,
        before_id: int | None = None,
    ) -> list[dict[str, Any]]:
        self._validate_conversation_id(conversation_id)
        safe_limit = self._validate_limit(limit, self.MAX_MESSAGE_LIMIT)

        if before_id is not None:
            if isinstance(before_id, bool) or not isinstance(before_id, int):
                raise ValueError("Message cursor must be an integer.")
            if before_id <= 0:
                raise ValueError("Message cursor must be positive.")

        query = """
            SELECT id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
        """
        parameters: list[Any] = [conversation_id]

        if before_id is not None:
            query += " AND id < ?"
            parameters.append(before_id)

        query += " ORDER BY id DESC LIMIT ?"
        parameters.append(safe_limit)

        with self.database.connect() as connection:
            rows = connection.execute(query, parameters).fetchall()

        return [
            {
                "id": row["id"],
                "role": row["role"],
                "content": row["content"],
                "created_at": row["created_at"],
            }
            for row in reversed(rows)
        ]

    def list_conversations(
        self,
        limit: int = DEFAULT_CONVERSATION_LIMIT,
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        safe_limit = self._validate_limit(
            limit,
            self.MAX_CONVERSATION_LIMIT,
        )

        query = """
            SELECT
                c.id,
                c.title,
                c.created_at,
                c.updated_at,
                COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m ON m.conversation_id = c.id
        """
        parameters: list[Any] = []

        if search is not None:
            if not isinstance(search, str):
                raise ValueError("Search query must be text.")

            cleaned_search = search.strip()
            if cleaned_search:
                query += """
                    WHERE c.title LIKE ?
                    OR EXISTS (
                        SELECT 1
                        FROM messages searchable
                        WHERE searchable.conversation_id = c.id
                        AND searchable.content LIKE ?
                    )
                """
                pattern = f"%{cleaned_search}%"
                parameters.extend([pattern, pattern])

        query += """
            GROUP BY c.id
            ORDER BY c.updated_at DESC, c.id DESC
            LIMIT ?
        """
        parameters.append(safe_limit)

        with self.database.connect() as connection:
            rows = connection.execute(query, parameters).fetchall()

        return [dict(row) for row in rows]

    def get_conversation(self, conversation_id: int) -> dict[str, Any] | None:
        self._validate_conversation_id(conversation_id)

        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT
                    c.id,
                    c.title,
                    c.created_at,
                    c.updated_at,
                    COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                WHERE c.id = ?
                GROUP BY c.id
                """,
                (conversation_id,),
            ).fetchone()

        return dict(row) if row else None

    def rename(self, conversation_id: int, title: str) -> bool:
        self._validate_conversation_id(conversation_id)

        if not isinstance(title, str):
            raise ValueError("Conversation title must be text.")

        cleaned_title = " ".join(title.strip().split())[:100]
        if not cleaned_title:
            raise ValueError("Conversation title cannot be empty.")

        with self.database.connect() as connection:
            cursor = connection.execute(
                """
                UPDATE conversations
                SET title = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (cleaned_title, conversation_id),
            )

        return cursor.rowcount > 0

    def count_messages(self, conversation_id: int) -> int:
        self._validate_conversation_id(conversation_id)

        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM messages
                WHERE conversation_id = ?
                """,
                (conversation_id,),
            ).fetchone()

        return int(row["total"])

    def delete(self, conversation_id: int) -> bool:
        self._validate_conversation_id(conversation_id)

        with self.database.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )

        return cursor.rowcount > 0
