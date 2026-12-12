"""SQLite persistence layer. Connections are scoped to individual operations."""
import sqlite3
from contextlib import contextmanager

class TaskRepository:
    def __init__(self, path):
        self.path = path
        with self.connection() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY, title TEXT NOT NULL,
                due_date TEXT NOT NULL, priority TEXT NOT NULL
                CHECK(priority IN ('Low','Medium','High')),
                completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0,1)))''')

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def as_task(row):
        task = dict(row)
        task['completed'] = bool(task['completed'])
        return task

    def list(self):
        with self.connection() as db:
            return [self.as_task(r) for r in db.execute(
                'SELECT * FROM tasks ORDER BY completed, due_date, id')]

    def create(self, title, due_date, priority):
        with self.connection() as db:
            cur = db.execute('INSERT INTO tasks(title,due_date,priority) VALUES(?,?,?)',
                             (title, due_date, priority))
            return self.as_task(db.execute('SELECT * FROM tasks WHERE id=?', (cur.lastrowid,)).fetchone())

    def set_completed(self, task_id, completed):
        with self.connection() as db:
            cur = db.execute('UPDATE tasks SET completed=? WHERE id=?', (int(completed), task_id))
            if not cur.rowcount:
                return None
            return self.as_task(db.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone())

    def delete(self, task_id):
        with self.connection() as db:
            return bool(db.execute('DELETE FROM tasks WHERE id=?', (task_id,)).rowcount)
