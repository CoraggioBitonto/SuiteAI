from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any


def default_user_data_dir() -> Path:
    """Documents/SuiteAI in the user's home, on macOS and Windows alike."""
    return Path.home() / "Documents" / "SuiteAI"


def configured_data_dir() -> Path:
    """Folder from SUITEAI_DATA_DIR.

    Unset: .suiteai-data in the working directory (development). Empty, or still holding an
    unexpanded placeholder such as "${DOCUMENTS}/SuiteAI" (Claude Desktop passes some config
    values through unchanged): the user's Documents/SuiteAI, with a note on stderr.
    """
    value = os.getenv("SUITEAI_DATA_DIR")
    if value is None:
        return Path(".suiteai-data")
    value = value.strip()
    if not value or "${" in value:
        fallback = default_user_data_dir()
        print(f"SuiteAI: data folder {value!r} is not a usable path, using {fallback}",
              file=sys.stderr)
        return fallback
    return Path(value).expanduser()


def data_root() -> Path:
    root = configured_data_dir().resolve()
    root.mkdir(parents=True, exist_ok=True)
    (root / "documents").mkdir(exist_ok=True)
    return root


class Archive:
    def __init__(self, root: Path | None = None):
        self.root = root or data_root()
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / 'documents').mkdir(exist_ok=True)
        self.db_path = self.root / "suiteai.sqlite3"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self) -> None:
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY, url TEXT UNIQUE NOT NULL, category TEXT NOT NULL,
                title TEXT NOT NULL, act_number TEXT, act_date TEXT, subject TEXT,
                local_path TEXT, sha256 TEXT, text TEXT DEFAULT '', attachments TEXT DEFAULT '[]',
                downloaded_at TEXT DEFAULT CURRENT_TIMESTAMP
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_documents_category ON documents(category)")
            db.execute("""CREATE TABLE IF NOT EXISTS cards (
                card_url TEXT NOT NULL, category TEXT NOT NULL,
                seen_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (card_url, category)
            )""")

    def has_card(self, card_url: str, category: str) -> bool:
        """True once every act published on this albo card has been archived."""
        with self._connect() as db:
            return db.execute("SELECT 1 FROM cards WHERE card_url=? AND category=?",
                              (card_url, category)).fetchone() is not None

    def mark_card(self, card_url: str, category: str) -> None:
        with self._connect() as db:
            db.execute("INSERT OR IGNORE INTO cards (card_url, category) VALUES (?, ?)", (card_url, category))

    def has_url(self, url: str) -> bool:
        with self._connect() as db:
            return db.execute("SELECT 1 FROM documents WHERE url=?", (url,)).fetchone() is not None

    def get(self, document_id: int) -> dict:
        with self._connect() as db:
            row = db.execute('SELECT * FROM documents WHERE id=?', (document_id,)).fetchone()
        if row is None:
            raise ValueError('Document not found')
        return dict(row)

    def upsert(self, record: dict[str, Any]) -> None:
        with self._connect() as db:
            db.execute("""INSERT INTO documents
                (url, category, title, act_number, act_date, subject, local_path, sha256, text, attachments)
                VALUES (:url,:category,:title,:act_number,:act_date,:subject,:local_path,:sha256,:text,:attachments)
                ON CONFLICT(url) DO UPDATE SET category=excluded.category, title=excluded.title,
                act_number=excluded.act_number, act_date=excluded.act_date, subject=excluded.subject,
                local_path=excluded.local_path, sha256=excluded.sha256, text=excluded.text,
                attachments=excluded.attachments""", {**record, "attachments": json.dumps(record.get("attachments", []))})

    def search(self, query: str = "", category: str | list[str] | None = None, limit: int = 20) -> list[dict[str, Any]]:
        if not 1 <= limit <= 1000:
            raise ValueError('limit must be between 1 and 1000')
        clauses, params = ["1=1"], []
        if query:
            clauses.append("(title LIKE ? OR subject LIKE ? OR text LIKE ?)")
            value = f"%{query}%"
            params.extend([value, value, value])
        if category:
            categories = [category] if isinstance(category, str) else list(category)
            clauses.append(f"category IN ({','.join('?' * len(categories))})")
            params.extend(categories)
        params.append(limit)
        with self._connect() as db:
            rows = db.execute(f"SELECT * FROM documents WHERE {' AND '.join(clauses)} ORDER BY substr(act_date, 7, 4) || substr(act_date, 4, 2) || substr(act_date, 1, 2) DESC, id DESC LIMIT ?", params).fetchall()
        return [dict(row) for row in rows]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
