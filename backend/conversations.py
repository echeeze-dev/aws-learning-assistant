import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class ConversationStore:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self.db_path)
        connection.execute("PRAGMA foreign_keys = ON")

        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self):
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    collection_name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    sources_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id)
                        REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS session_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    stored_path TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    uploaded_at TEXT NOT NULL,
                    FOREIGN KEY (session_id)
                        REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS messages_session_idx
                    ON messages(session_id, id);
                CREATE INDEX IF NOT EXISTS documents_session_idx
                    ON session_documents(session_id, id);
                CREATE UNIQUE INDEX IF NOT EXISTS
                    documents_session_filename_idx
                    ON session_documents(session_id, filename);
                """
            )

    def ensure_initial_session(self):
        session_id = "aws-default"

        with self._connection() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO sessions (
                    id, title, collection_name, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    "AWS学習資料",
                    "aws_documents",
                    utc_now(),
                    utc_now(),
                ),
            )

        return session_id

    def create_session(self, title="新しいチャット"):
        session_id = str(uuid4())
        collection_name = f"session_{session_id.replace('-', '_')}"
        timestamp = utc_now()

        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO sessions (
                    id, title, collection_name, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    title,
                    collection_name,
                    timestamp,
                    timestamp,
                ),
            )

        return session_id

    def list_sessions(self):
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, title, collection_name, created_at, updated_at
                FROM sessions
                ORDER BY updated_at DESC
                """
            ).fetchall()

        return [
            {
                "id": row[0],
                "title": row[1],
                "collection_name": row[2],
                "created_at": row[3],
                "updated_at": row[4],
            }
            for row in rows
        ]

    def get_session(self, session_id):
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT id, title, collection_name, created_at, updated_at
                FROM sessions
                WHERE id = ?
                """,
                (session_id,),
            ).fetchone()

        if row is None:
            return None

        return {
            "id": row[0],
            "title": row[1],
            "collection_name": row[2],
            "created_at": row[3],
            "updated_at": row[4],
        }

    def add_message(self, session_id, role, content, sources=None):
        timestamp = utc_now()

        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO messages (
                    session_id, role, content, sources_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    role,
                    content,
                    json.dumps(sources or [], ensure_ascii=False),
                    timestamp,
                ),
            )
            connection.execute(
                """
                UPDATE sessions
                SET updated_at = ?
                WHERE id = ?
                """,
                (timestamp, session_id),
            )

        return cursor.lastrowid

    def load_messages(self, session_id):
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT role, content, sources_json, created_at
                FROM messages
                WHERE session_id = ?
                ORDER BY id
                """,
                (session_id,),
            ).fetchall()

        messages = []

        for role, content, sources_json, created_at in rows:
            try:
                sources = json.loads(sources_json)
            except json.JSONDecodeError:
                sources = []

            messages.append({
                "role": role,
                "content": content,
                "sources": sources,
                "created_at": created_at,
            })

        return messages

    def update_title(self, session_id, title):
        with self._connection() as connection:
            connection.execute(
                """
                UPDATE sessions
                SET title = ?, updated_at = ?
                WHERE id = ?
                """,
                (title, utc_now(), session_id),
            )

    def delete_session(self, session_id):
        with self._connection() as connection:
            connection.execute(
                "DELETE FROM sessions WHERE id = ?",
                (session_id,),
            )

    def add_document(
        self,
        session_id,
        filename,
        stored_path,
        content_hash,
    ):
        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO session_documents (
                    session_id, filename, stored_path,
                    content_hash, uploaded_at
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(session_id, filename)
                DO UPDATE SET
                    stored_path = excluded.stored_path,
                    content_hash = excluded.content_hash,
                    uploaded_at = excluded.uploaded_at
                """,
                (
                    session_id,
                    filename,
                    str(stored_path),
                    content_hash,
                    utc_now(),
                ),
            )

        return cursor.lastrowid

    def list_documents(self, session_id):
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, filename, stored_path, content_hash, uploaded_at
                FROM session_documents
                WHERE session_id = ?
                ORDER BY id
                """,
                (session_id,),
            ).fetchall()

        return [
            {
                "id": row[0],
                "filename": row[1],
                "stored_path": row[2],
                "content_hash": row[3],
                "uploaded_at": row[4],
            }
            for row in rows
        ]

    def delete_document(self, document_id):
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT stored_path
                FROM session_documents
                WHERE id = ?
                """,
                (document_id,),
            ).fetchone()

            if row is None:
                return None

            connection.execute(
                "DELETE FROM session_documents WHERE id = ?",
                (document_id,),
            )

        return row[0]
