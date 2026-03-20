import sqlite3
import json
from typing import Optional, List
from datetime import datetime
from domains.gestures.types.gesture_types import UserDto, GestureConfig
from domains.gestures.repo.gesture_repo import GestureRepo

class SqliteGestureRepo(GestureRepo):
    def __init__(self, db_path: str = "motion_play.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    password_hash BLOB,
                    created_at TEXT,
                    gestures_json TEXT
                )
            """)

    def get_user(self, username: str) -> Optional[UserDto]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT username, password_hash, created_at, gestures_json FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()
            if not row:
                return None
            
            gestures_raw = json.loads(row[3])
            return UserDto(
                username=row[0],
                password_hash=row[1],
                created_at=datetime.fromisoformat(row[2]),
                gestures=[GestureConfig(**g) for g in gestures_raw]
            )

    def upsert_user(self, user: UserDto) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO users (username, password_hash, created_at, gestures_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                    password_hash = excluded.password_hash,
                    gestures_json = excluded.gestures_json
            """, (
                user.username,
                user.password_hash,
                user.created_at.isoformat(),
                json.dumps([g.model_dump(mode='json') for g in user.gestures])
            ))

    def add_gesture_to_user(self, username: str, gesture: GestureConfig) -> None:
        user = self.get_user(username)
        if user:
            user.gestures.append(gesture)
            self.upsert_user(user)

    def delete_gesture_from_user(self, username: str, gesture_id: int) -> None:
        user = self.get_user(username)
        if user:
            user.gestures = [g for g in user.gestures if g.gesture_id != gesture_id]
            self.upsert_user(user)

    def update_gesture_in_user(self, username: str, gesture_id: int, update_fields: dict) -> None:
        user = self.get_user(username)
        if user:
            for g in user.gestures:
                if g.gesture_id == gesture_id:
                    # Update fields dynamically
                    for k, v in update_fields.items():
                        if hasattr(g, k):
                            setattr(g, k, v)
                    g.updated_at = datetime.utcnow()
            self.upsert_user(user)
