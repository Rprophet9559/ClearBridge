"""Persist settings and metadata only: never text, audio, action parameters or keys."""
import sqlite3
from contextlib import contextmanager

class Store:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS activity (id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP, request_id TEXT, kind TEXT, outcome TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS preferences (name TEXT PRIMARY KEY, value TEXT)')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        try:
            with db: yield db
        finally: db.close()

    def record(self, request_id, kind, outcome):
        with self.connect() as db:
            db.execute('INSERT INTO activity(request_id,kind,outcome) VALUES (?,?,?)', (request_id,kind,outcome))

    def history(self):
        with self.connect() as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute('SELECT * FROM activity ORDER BY id DESC LIMIT 50')]

    def preferences(self):
        with self.connect() as db: return dict(db.execute('SELECT name,value FROM preferences'))

    def save_preferences(self, values):
        with self.connect() as db:
            db.executemany('INSERT OR REPLACE INTO preferences(name,value) VALUES (?,?)', values.items())
