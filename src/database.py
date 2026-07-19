from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class Database:
    """SQLite data-access layer for the desktop social network."""

    def __init__(self, db_path: str | Path = "data/social_network.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    @staticmethod
    def _hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
        password_salt = salt or os.urandom(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            password_salt,
            200_000,
        )
        return password_hash.hex(), password_salt.hex()

    def _initialize_schema(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            repost_of INTEGER,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (repost_of) REFERENCES posts(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS likes (
            user_id INTEGER NOT NULL,
            post_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (user_id, post_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            post_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE
        );
        """

        with self._connect() as connection:
            connection.executescript(schema)

    def create_user(
        self,
        first_name: str,
        last_name: str,
        username: str,
        password: str,
    ) -> int:
        first_name = first_name.strip()
        last_name = last_name.strip()
        username = username.strip()

        if not all((first_name, last_name, username, password)):
            raise ValueError("All fields are required.")
        if len(username) < 3:
            raise ValueError("Username must contain at least 3 characters.")
        if len(password) < 6:
            raise ValueError("Password must contain at least 6 characters.")
        if not username.replace("_", "").isalnum():
            raise ValueError(
                "Username may contain letters, numbers, and underscores only."
            )

        password_hash, password_salt = self._hash_password(password)

        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO users (
                        first_name,
                        last_name,
                        username,
                        password_hash,
                        password_salt,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        first_name,
                        last_name,
                        username,
                        password_hash,
                        password_salt,
                        self._now(),
                    ),
                )
                return int(cursor.lastrowid)
        except sqlite3.IntegrityError as error:
            raise ValueError("This username is already registered.") from error

    def authenticate_user(
        self,
        username: str,
        password: str,
    ) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    first_name,
                    last_name,
                    username,
                    password_hash,
                    password_salt
                FROM users
                WHERE username = ?
                """,
                (username.strip(),),
            ).fetchone()

        if row is None:
            return None

        candidate_hash, _ = self._hash_password(
            password,
            bytes.fromhex(row["password_salt"]),
        )

        if not hmac.compare_digest(candidate_hash, row["password_hash"]):
            return None

        return {
            "id": row["id"],
            "first_name": row["first_name"],
            "last_name": row["last_name"],
            "username": row["username"],
        }

    def create_post(
        self,
        user_id: int,
        content: str,
        repost_of: int | None = None,
    ) -> int:
        content = content.strip()

        if not content:
            raise ValueError("Post content cannot be empty.")
        if len(content) > 500:
            raise ValueError("Post content cannot exceed 500 characters.")

        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO posts (user_id, content, repost_of, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, content, repost_of, self._now()),
            )
            return int(cursor.lastrowid)

    def list_posts(self, current_user_id: int) -> list[dict[str, Any]]:
        query = """
        SELECT
            p.id,
            p.user_id,
            p.content,
            p.repost_of,
            p.created_at,
            u.username,
            original_user.username AS original_username,
            (
                SELECT COUNT(*)
                FROM likes l
                WHERE l.post_id = p.id
            ) AS like_count,
            (
                SELECT COUNT(*)
                FROM comments c
                WHERE c.post_id = p.id
            ) AS comment_count,
            EXISTS (
                SELECT 1
                FROM likes current_like
                WHERE current_like.post_id = p.id
                  AND current_like.user_id = ?
            ) AS liked_by_current_user
        FROM posts p
        JOIN users u ON u.id = p.user_id
        LEFT JOIN posts original_post ON original_post.id = p.repost_of
        LEFT JOIN users original_user ON original_user.id = original_post.user_id
        ORDER BY p.id DESC
        """

        with self._connect() as connection:
            rows = connection.execute(query, (current_user_id,)).fetchall()

        return [dict(row) for row in rows]

    def toggle_like(self, user_id: int, post_id: int) -> bool:
        """Toggle a like and return True when the post is liked afterwards."""
        with self._connect() as connection:
            existing = connection.execute(
                """
                SELECT 1
                FROM likes
                WHERE user_id = ? AND post_id = ?
                """,
                (user_id, post_id),
            ).fetchone()

            if existing:
                connection.execute(
                    """
                    DELETE FROM likes
                    WHERE user_id = ? AND post_id = ?
                    """,
                    (user_id, post_id),
                )
                return False

            connection.execute(
                """
                INSERT INTO likes (user_id, post_id, created_at)
                VALUES (?, ?, ?)
                """,
                (user_id, post_id, self._now()),
            )
            return True

    def list_likes(self, post_id: int) -> list[str]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT u.username
                FROM likes l
                JOIN users u ON u.id = l.user_id
                WHERE l.post_id = ?
                ORDER BY l.created_at
                """,
                (post_id,),
            ).fetchall()

        return [row["username"] for row in rows]

    def add_comment(self, user_id: int, post_id: int, content: str) -> int:
        content = content.strip()

        if not content:
            raise ValueError("Comment cannot be empty.")
        if len(content) > 300:
            raise ValueError("Comment cannot exceed 300 characters.")

        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO comments (user_id, post_id, content, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, post_id, content, self._now()),
            )
            return int(cursor.lastrowid)

    def list_comments(self, post_id: int) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    c.id,
                    c.content,
                    c.created_at,
                    u.username
                FROM comments c
                JOIN users u ON u.id = c.user_id
                WHERE c.post_id = ?
                ORDER BY c.id
                """,
                (post_id,),
            ).fetchall()

        return [dict(row) for row in rows]

    def repost(self, user_id: int, post_id: int) -> int:
        with self._connect() as connection:
            post = connection.execute(
                """
                SELECT content
                FROM posts
                WHERE id = ?
                """,
                (post_id,),
            ).fetchone()

        if post is None:
            raise ValueError("The selected post no longer exists.")

        return self.create_post(
            user_id=user_id,
            content=post["content"],
            repost_of=post_id,
        )

    def delete_post(self, post_id: int, user_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                DELETE FROM posts
                WHERE id = ? AND user_id = ?
                """,
                (post_id, user_id),
            )
            return cursor.rowcount > 0
