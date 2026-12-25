import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
import threading
from uuid import uuid4


SQLITE_TIMEOUT_SECONDS = 10
LLM_QUOTA_LOCK_TIMEOUT_SECONDS = 0.25


class Store:
    def __init__(self, path: str):
        self.path = Path(path)
        # Changes to listings or their vectors made through this store, so a cache can tell it is out of date.
        self.identity = uuid4().hex
        self.version = 0
        self._version_lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS posts (
                    post_id INTEGER PRIMARY KEY,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS post_index_versions (
                    post_id INTEGER PRIMARY KEY REFERENCES posts(post_id) ON DELETE CASCADE,
                    version TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS post_vectors (
                    post_id INTEGER NOT NULL REFERENCES posts(post_id) ON DELETE CASCADE,
                    channel TEXT NOT NULL,
                    model TEXT NOT NULL,
                    source TEXT NOT NULL,
                    vector BLOB NOT NULL,
                    PRIMARY KEY (post_id, channel, model, source)
                );
                CREATE INDEX IF NOT EXISTS post_vectors_by_model ON post_vectors(channel, model);
                CREATE TABLE IF NOT EXISTS events (
                    event_id INTEGER PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    post_id INTEGER NOT NULL,
                    kind TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS events_by_user ON events(user_id);
                CREATE TABLE IF NOT EXISTS searches (
                    search_id INTEGER PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    constraints_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS searches_by_user ON searches(user_id);
                CREATE TABLE IF NOT EXISTS sessions (
                    user_id INTEGER NOT NULL,
                    session_id TEXT NOT NULL,
                    constraints_json TEXT NOT NULL,
                    PRIMARY KEY (user_id, session_id)
                );
                CREATE TABLE IF NOT EXISTS documents (
                    document_id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS document_passages (
                    document_id INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
                    position INTEGER NOT NULL,
                    heading TEXT NOT NULL,
                    text TEXT NOT NULL,
                    PRIMARY KEY (document_id, position)
                );
                CREATE TABLE IF NOT EXISTS llm_daily_requests (
                    utc_day TEXT PRIMARY KEY,
                    request_count INTEGER NOT NULL
                );
            """)
            # Events had no time. Old rows stay NULL: the time cannot be recovered.
            if "created_at" not in {row[1] for row in db.execute("PRAGMA table_info(events)")}:
                db.execute("ALTER TABLE events ADD COLUMN created_at TEXT")

    @contextmanager
    def connection(self, *, timeout: float = SQLITE_TIMEOUT_SECONDS):
        with closing(sqlite3.connect(self.path, timeout=timeout)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            yield db

    def reserve_llm_request(self, daily_limit: int) -> bool:
        if daily_limit == 0:
            return False
        today = datetime.now(timezone.utc).date().isoformat()
        with self.connection(timeout=LLM_QUOTA_LOCK_TIMEOUT_SECONDS) as db:
            result = db.execute("""
                INSERT INTO llm_daily_requests (utc_day, request_count) VALUES (?, 1)
                ON CONFLICT (utc_day) DO UPDATE SET request_count = request_count + 1
                WHERE request_count < ?
            """, (today, daily_limit))
            return result.rowcount > 0

    def put_document(self, document_id: int, title: str, passages: list[tuple[str, str]]) -> None:
        with self.connection() as db:
            db.execute("DELETE FROM documents WHERE document_id = ?", (document_id,))
            db.execute("INSERT INTO documents VALUES (?, ?)", (document_id, title))
            db.executemany("INSERT INTO document_passages VALUES (?, ?, ?, ?)",
                           ((document_id, position, *passage) for position, passage in enumerate(passages)))

    def delete_document(self, document_id: int) -> None:
        with self.connection() as db:
            db.execute("DELETE FROM documents WHERE document_id = ?", (document_id,))

    def retain_documents(self, document_ids: list[int]) -> None:
        with self.connection() as db:
            db.execute("DELETE FROM documents WHERE document_id NOT IN (SELECT value FROM json_each(?))",
                       (json.dumps(document_ids),))

    def passages(self) -> list[dict]:
        with self.connection() as db:
            rows = db.execute("""
                SELECT title, heading, text FROM document_passages JOIN documents USING (document_id)
                ORDER BY document_id, position
            """).fetchall()
        return [{"title": title, "heading": heading, "text": text} for title, heading, text in rows]

    def put_post(
        self, post_id: int, payload: dict, keys: tuple[tuple[str, str, str], ...] = (),
    ) -> tuple[str, list[tuple[str, str, str]]]:
        version = uuid4().hex
        with self.connection() as db:
            db.execute("""
                INSERT INTO posts VALUES (?, ?)
                ON CONFLICT(post_id) DO UPDATE SET payload = excluded.payload
            """, (post_id, json.dumps(payload)))
            db.execute("""
                INSERT INTO post_index_versions VALUES (?, ?)
                ON CONFLICT(post_id) DO UPDATE SET version = excluded.version
            """, (post_id, version))
            existing = set(db.execute(
                "SELECT channel, model, source FROM post_vectors WHERE post_id = ?", (post_id,),
            ))
            db.executemany("""
                DELETE FROM post_vectors WHERE post_id = ? AND channel = ? AND model = ? AND source = ?
            """, ((post_id, *key) for key in existing.difference(keys)))
        self._changed()
        return version, [key for key in keys if key not in existing]

    def _changed(self) -> None:
        with self._version_lock:
            self.version += 1

    def put_vector(self, post_id: int, version: str, key: tuple[str, str, str], vector: bytes) -> bool:
        with self.connection() as db:
            result = db.execute("""
                INSERT INTO post_vectors (post_id, channel, model, source, vector)
                SELECT post_id, ?, ?, ?, ? FROM post_index_versions WHERE post_id = ? AND version = ?
            """, (*key, vector, post_id, version))
            added = result.rowcount > 0
        if added:
            self._changed()
        return added

    def search_data(self, models: dict[str, str]) -> tuple[dict[int, dict], dict[str, list[tuple[int, str, bytes]]]]:
        with self.connection() as db:
            db.execute("BEGIN")
            return self._posts(db), self._vectors(db, models)

    @staticmethod
    def _vectors(db: sqlite3.Connection, models: dict[str, str]) -> dict[str, list[tuple[int, str, bytes]]]:
        return {
            channel: db.execute("""
                SELECT post_id, source, vector FROM post_vectors WHERE channel = ? AND model = ?
            """, (channel, model)).fetchall()
            for channel, model in models.items()
        }

    def delete_post(self, post_id: int) -> None:
        with self.connection() as db:
            db.execute("DELETE FROM posts WHERE post_id = ?", (post_id,))
        self._changed()

    def count_posts(self) -> int:
        with self.connection() as db:
            return db.execute("SELECT COUNT(*) FROM posts").fetchone()[0]

    def posts(self) -> dict[int, dict]:
        with self.connection() as db:
            return self._posts(db)

    @staticmethod
    def _posts(db: sqlite3.Connection) -> dict[int, dict]:
        return {
            post_id: json.loads(payload)
            for post_id, payload in db.execute("SELECT post_id, payload FROM posts")
        }

    def record_event(self, user_id: int, post_id: int, kind: str) -> None:
        with self.connection() as db:
            db.execute(
                "INSERT INTO events (user_id, post_id, kind, created_at) VALUES (?, ?, ?, ?)",
                (user_id, post_id, kind, datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )

    def record_search(self, user_id: int, constraints: list[dict], keep: int = 50) -> None:
        """Only what the parser understood is kept, never the words typed. Repeating the last search adds nothing."""
        if not constraints:
            return
        value = json.dumps(constraints, sort_keys=True)
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            last = db.execute("SELECT constraints_json FROM searches WHERE user_id = ? ORDER BY search_id DESC LIMIT 1",
                              (user_id,)).fetchone()
            if not last or last[0] != value:
                db.execute("INSERT INTO searches (user_id, constraints_json) VALUES (?, ?)", (user_id, value))
            db.execute("""
                DELETE FROM searches WHERE user_id = ? AND search_id NOT IN
                    (SELECT search_id FROM searches WHERE user_id = ? ORDER BY search_id DESC LIMIT ?)
            """, (user_id, user_id, keep))

    def recent_searches(self, user_id: int, limit: int) -> list[list[dict]]:
        """Oldest first."""
        with self.connection() as db:
            rows = db.execute("SELECT constraints_json FROM searches WHERE user_id = ? ORDER BY search_id DESC LIMIT ?",
                              (user_id, limit)).fetchall()
        return [json.loads(row[0]) for row in reversed(rows)]

    def recommendation_data(
        self, user_id: int, models: dict[str, str],
    ) -> tuple[dict[int, dict], list[tuple[int, str]], dict[str, list[tuple[int, str, bytes]]]]:
        """Posts, the user's (post, strongest signal) history from oldest to latest, and the posts' vectors."""
        with self.connection() as db:
            db.execute("BEGIN")
            posts = self._posts(db)
            events = db.execute("""
                SELECT post_id, kind FROM events
                WHERE user_id = ? AND kind IN ('VIEW', 'SAVE', 'UNSAVE', 'MESSAGE', 'LIKE', 'UNLIKE')
                ORDER BY event_id
            """, (user_id,))
            viewed = set()
            saved = set()
            messaged = set()
            liked = set()
            latest = {}
            for order, (post_id, kind) in enumerate(events):
                if kind == "VIEW":
                    viewed.add(post_id)
                elif kind == "SAVE":
                    saved.add(post_id)
                elif kind == "MESSAGE":
                    messaged.add(post_id)
                elif kind == "LIKE":
                    liked.add(post_id)
                else:
                    (saved if kind == "UNSAVE" else liked).discard(post_id)
                    continue
                latest[post_id] = order
            history = [(post_id, "MESSAGE" if post_id in messaged else "SAVE" if post_id in saved
                        else "LIKE" if post_id in liked else "VIEW")
                       for post_id in sorted((viewed | saved | messaged | liked) & posts.keys(), key=latest.__getitem__)]
            return posts, history, self._vectors(db, models)

    def session_constraints(self, user_id: int, session_id: str) -> list[dict]:
        """What the shopper has asked for so far in this session."""
        with self.connection() as db:
            row = db.execute("""
                SELECT constraints_json FROM sessions WHERE user_id = ? AND session_id = ?
            """, (user_id, session_id)).fetchone()
        return json.loads(row[0]) if row else []

    def merge_constraints(
        self, user_id: int, session_id: str, new: list[dict], removed: frozenset[str] = frozenset(),
    ) -> list[dict]:
        """Add this turn's constraints to the session. "*" in removed clears everything said before."""
        with self.connection() as db:
            # Serialize read-modify-write so concurrent turns cannot lose constraints.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""
                SELECT constraints_json FROM sessions WHERE user_id = ? AND session_id = ?
            """, (user_id, session_id)).fetchone()
            previous = json.loads(row[0]) if row else []
            before = next((item["value"] for item in previous if item["name"] == "category"), None)
            after = next((item["value"] for item in new if item["name"] == "category"), None)
            if before and after and before != after:
                # RAM, brand or noise cancelling belonged to the other kind of product; the budget still holds.
                previous = [item for item in previous if item["name"] == "price"]
            # A constraint can be taken back by its name ("price") or by the need that produced it ("gaming").
            previous = [] if "*" in removed else [item for item in previous
                                                  if item["name"] not in removed and item.get("need") not in removed]
            # "Not Samsung" and "Apple" are different things to say about the brand, so neither replaces the other.
            replaced = {(constraint["name"], constraint["operator"] == "ne") for constraint in new}
            merged = [item for item in previous if (item["name"], item["operator"] == "ne") not in replaced] + new
            db.execute("""
                INSERT INTO sessions VALUES (?, ?, ?)
                ON CONFLICT(user_id, session_id) DO UPDATE
                SET constraints_json = excluded.constraints_json
            """, (user_id, session_id, json.dumps(merged)))
            return merged


def newest_first(posts: dict[int, dict]) -> list[int]:
    def key(post_id):
        updated_at = posts[post_id].get("updatedAt")
        if not updated_at:
            return float("-inf"), post_id
        date = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
        timestamp = (date if date.tzinfo else date.replace(tzinfo=timezone.utc)).timestamp()
        return timestamp, post_id

    return sorted(posts, key=key, reverse=True)
