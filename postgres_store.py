"""PostgreSQL storage for a dedicated TransLingo database."""
from contextlib import ExitStack, contextmanager
import logging
import re
import sqlite3

import psycopg
from psycopg_pool import ConnectionPool, PoolTimeout


class Row(tuple):
    def keys(self):
        return self.columns

    def __getitem__(self, key):
        return super().__getitem__(self.columns.index(key) if isinstance(key, str) else key)


def rows(cursor):
    names = tuple(col.name for col in cursor.description or ())
    def make(values):
        row = Row(values)
        row.columns = names
        return row
    return make


def query(sql):
    # Shared chat queries use positional or named SQLite parameters.
    sql = re.sub(r":(viewer|cutoff|id)\b", r"%(\1)s", sql.replace("?", "%s"))
    return sql.replace("min(", "LEAST(").replace("max(", "GREATEST(")


class Connection:
    def __init__(self, conn):
        self.conn = conn
        self.stage = "initialize"

    def execute(self, sql, params=()):
        # Only record fixed operation labels, never SQL, parameters or exception text.
        self.stage = "query"
        if sql == "BEGIN IMMEDIATE":
            self.stage = "write_lock"
            # Serialize writes like the single SQLite writer, including concurrent signups.
            sql = "SELECT pg_advisory_xact_lock(718203)"
        elif sql == "BEGIN":
            sql = "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"
        elif sql.startswith("SELECT uid FROM firebase_users"):
            self.stage = "profile_lookup"
        elif sql.startswith("INSERT INTO "):
            table = sql.split()[2].split("(")[0]
            if table in ("users", "identities", "firebase_users", "sessions"):
                self.stage = "insert_" + table
        if isinstance(params, (list, tuple)):
            params = tuple(int(v) if isinstance(v, bool) else v for v in params)
        return self.conn.execute(query(sql), params)

    def executemany(self, sql, params):
        cursor = self.conn.cursor()
        cursor.executemany(query(sql), params)
        return cursor

    def commit(self):
        self.stage = "commit"
        self.conn.commit()


class Postgres:
    def __init__(self, url):
        self.url = url
        self.options = dict(row_factory=rows, prepare_threshold=None, connect_timeout=8)
        self.pool = ConnectionPool(url, open=True, min_size=0, max_size=5, timeout=3, max_idle=60,
                                   kwargs=self.options, check=self.check)

    @staticmethod
    def check(conn):
        # Exercise a real query through the Neon pooler, leaving no transaction open.
        with conn.transaction():
            conn.execute("SELECT 1").fetchone()

    @contextmanager
    def connect(self):
        db = None
        try:
            with ExitStack() as stack:
                try:
                    conn = stack.enter_context(self.pool.connection())
                except PoolTimeout:
                    # Only retry acquisition. Never replay a transaction or a failed commit.
                    logging.getLogger(__name__).warning("TransLingo DB pool timeout, opening fresh connection")
                    conn = stack.enter_context(psycopg.connect(self.url, **self.options))
                db = Connection(conn)
                yield db
        except (psycopg.Error, PoolTimeout) as exc:
            logging.getLogger(__name__).error(
                "TransLingo DB stage=%s error=%s sqlstate=%s",
                db.stage if db else "connect", type(exc).__name__, exc.sqlstate or "none")
            raise sqlite3.OperationalError("Postgres unavailable") from exc

    def initialize(self):
        with self.connect() as db:
            db.conn.execute("""
                CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                    name TEXT, lang TEXT, auto INTEGER DEFAULT 1, original INTEGER DEFAULT 0, revision BIGINT DEFAULT 0);
                CREATE TABLE IF NOT EXISTS firebase_users(subject TEXT PRIMARY KEY,uid TEXT UNIQUE REFERENCES users);
                CREATE TABLE IF NOT EXISTS identities(identifier TEXT PRIMARY KEY,uid TEXT UNIQUE REFERENCES users);
                CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,uid TEXT REFERENCES users,expires DOUBLE PRECISION);
                CREATE INDEX IF NOT EXISTS session_expiry ON sessions(expires);
                CREATE TABLE IF NOT EXISTS links(a TEXT,b TEXT,sender TEXT,status TEXT,PRIMARY KEY(a,b));
                CREATE TABLE IF NOT EXISTS translation_consent(uid TEXT,peer TEXT,allowed INTEGER NOT NULL,
                    own INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(uid,peer));
                CREATE TABLE IF NOT EXISTS messages(id BIGSERIAL PRIMARY KEY,a TEXT,b TEXT,sender TEXT,text TEXT,
                    lang TEXT,ts BIGINT,receipt INTEGER DEFAULT 0,hidden INTEGER DEFAULT 0);
                CREATE INDEX IF NOT EXISTS history ON messages(a,b,id);
                CREATE TABLE IF NOT EXISTS stories(id BIGSERIAL PRIMARY KEY,owner TEXT,created BIGINT,
                    body TEXT,photo BYTEA,theme INTEGER);
                CREATE INDEX IF NOT EXISTS story_expiry ON stories(created);
                CREATE TABLE IF NOT EXISTS story_views(rowid BIGSERIAL,story BIGINT REFERENCES stories ON DELETE CASCADE,
                    viewer TEXT,PRIMARY KEY(story,viewer));
            """)
