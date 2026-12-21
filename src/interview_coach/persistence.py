"""Persistence abstraction: one repository interface, two implementations.
In-memory for demos/tests; SQLite (stdlib) for durable local sessions.
Sessions serialise to a JSON payload; id/track/state are also columns so
listing/filtering never needs to parse every payload."""
from __future__ import annotations
import copy, json, sqlite3, threading
from abc import ABC, abstractmethod
from .models import Session
from .errors import SessionNotFoundError

class SessionRepository(ABC):
    @abstractmethod
    def save(self, session: Session) -> Session: ...
    @abstractmethod
    def get(self, session_id: str) -> Session: ...
    @abstractmethod
    def list(self, track: str | None = None, state: str | None = None) -> list: ...
    @abstractmethod
    def delete(self, session_id: str) -> bool: ...

class InMemorySessionRepository(SessionRepository):
    def __init__(self): self._data = {}; self._lock = threading.Lock()
    def save(self, session):
        with self._lock: self._data[session.id] = copy.deepcopy(session)
        return session
    def get(self, session_id):
        with self._lock:
            s = self._data.get(session_id)
            if s is None: raise SessionNotFoundError("session not found")
            return copy.deepcopy(s)
    def list(self, track=None, state=None):
        with self._lock: items = [copy.deepcopy(s) for s in self._data.values()]
        return [s for s in items if (track is None or s.track==track) and (state is None or s.state.value==state)]
    def delete(self, session_id):
        with self._lock: return self._data.pop(session_id, None) is not None

class SQLiteSessionRepository(SessionRepository):
    def __init__(self, path: str = "coach.db"):
        self.path = path
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock, self._conn:
            self._conn.execute("""CREATE TABLE IF NOT EXISTS sessions(
                id TEXT PRIMARY KEY, track TEXT NOT NULL, state TEXT NOT NULL,
                updated_at TEXT NOT NULL, payload TEXT NOT NULL)""")
            self._conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_track ON sessions(track)")
    def save(self, session):
        payload = json.dumps(session.to_dict())
        with self._lock, self._conn:
            self._conn.execute("INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?)",
                (session.id, session.track, session.state.value, session.updated_at, payload))
        return session
    def get(self, session_id):
        with self._lock:
            row = self._conn.execute("SELECT payload FROM sessions WHERE id=?", (session_id,)).fetchone()
        if row is None: raise SessionNotFoundError("session not found")
        return Session.from_dict(json.loads(row[0]))
    def list(self, track=None, state=None):
        sql, args = "SELECT payload FROM sessions WHERE 1=1", []
        if track: sql += " AND track=?"; args.append(track)
        if state: sql += " AND state=?"; args.append(state)
        sql += " ORDER BY updated_at"
        with self._lock: rows = self._conn.execute(sql, args).fetchall()
        return [Session.from_dict(json.loads(r[0])) for r in rows]
    def delete(self, session_id):
        with self._lock, self._conn:
            cur = self._conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
        return cur.rowcount > 0
    def close(self):
        with self._lock: self._conn.close()

def repository_for(db_path: str) -> SessionRepository:
    return InMemorySessionRepository() if db_path == ":memory:" else SQLiteSessionRepository(db_path)
