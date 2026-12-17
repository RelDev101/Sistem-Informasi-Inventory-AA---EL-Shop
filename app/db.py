from pathlib import Path
import sqlite3
from flask import current_app, g


def get_db():
    if 'db' not in g:
        path = Path(current_app.config['DATABASE_PATH'])
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA foreign_keys = ON')
        connection.execute('PRAGMA busy_timeout = 10000')
        g.db = connection
    return g.db


def close_db(_error=None):
    connection = g.pop('db', None)
    if connection is not None:
        connection.close()


def init_db():
    schema_path = Path(current_app.root_path) / 'schema.sql'
    get_db().executescript(schema_path.read_text(encoding='utf-8'))
