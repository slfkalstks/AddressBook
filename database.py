import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), "addressbook.db")


def get_connection():
    """새 SQLite 연결을 생성한다. (Row 팩토리 + 외래키 ON)"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_session(commit=False):
    """연결 수명을 자동 관리하는 컨텍스트 매니저.

    commit=True 면 블록이 정상 종료될 때 커밋하고, 예외가 나면
    롤백한다. 어느 경우든 연결은 반드시 닫힌다.
    """
    conn = get_connection()
    try:
        yield conn
        if commit:
            conn.commit()
    except Exception:
        if commit:
            conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """테이블과 인덱스를 생성한다. (이미 있으면 건너뜀)"""
    with db_session(commit=True) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS groups (
                group_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL UNIQUE,
                description TEXT
            );

            CREATE TABLE IF NOT EXISTS contacts (
                contact_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                phone       TEXT,
                email       TEXT,
                address     TEXT,
                birthday    TEXT,
                memo        TEXT,
                is_favorite INTEGER NOT NULL DEFAULT 0,
                group_id    INTEGER REFERENCES groups(group_id) ON DELETE SET NULL,
                created_at  TEXT    DEFAULT (datetime('now','localtime'))
            );

            CREATE TABLE IF NOT EXISTS phone_numbers (
                phone_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                contact_id INTEGER NOT NULL REFERENCES contacts(contact_id) ON DELETE CASCADE,
                label      TEXT    NOT NULL DEFAULT 'mobile',
                number     TEXT    NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_contacts_name     ON contacts(name);
            CREATE INDEX IF NOT EXISTS idx_contacts_group    ON contacts(group_id);
            CREATE INDEX IF NOT EXISTS idx_contacts_favorite ON contacts(is_favorite);
            CREATE INDEX IF NOT EXISTS idx_phone_contact     ON phone_numbers(contact_id);
            """
        )
