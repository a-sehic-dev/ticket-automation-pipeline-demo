from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, Iterator, Any

from parser import TicketListing


class TicketDatabase:
    def __init__(self, db_path: str | Path = "tickets.db") -> None:
        self.db_path = Path(db_path)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_name TEXT NOT NULL,
                    date TEXT NOT NULL,
                    location TEXT NOT NULL,
                    price REAL NOT NULL,
                    available_tickets INTEGER,
                    source_url TEXT NOT NULL,
                    scraped_at TEXT NOT NULL
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tickets_date ON tickets(date);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tickets_scraped_at ON tickets(scraped_at);")
            conn.commit()

    def insert_many(self, listings: Iterable[TicketListing], scraped_at: str) -> int:
        rows = []
        for l in listings:
            d = asdict(l)
            rows.append(
                (
                    d["event_name"],
                    d["date"],
                    d["location"],
                    float(d["price"]),
                    d["available_tickets"],
                    d["source_url"],
                    scraped_at,
                )
            )

        if not rows:
            return 0

        with self.connect() as conn:
            cur = conn.executemany(
                """
                INSERT INTO tickets (
                    event_name, date, location, price, available_tickets, source_url, scraped_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.commit()
            return cur.rowcount if cur.rowcount is not None else len(rows)

    def fetch_all(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            cur = conn.execute(
                """
                SELECT id, event_name, date, location, price, available_tickets, source_url, scraped_at
                FROM tickets
                ORDER BY scraped_at DESC, id DESC
                """
            )
            return [dict(r) for r in cur.fetchall()]

    def fetch_latest(self, limit: int = 10) -> list[dict[str, Any]]:
        with self.connect() as conn:
            cur = conn.execute(
                """
                SELECT id, event_name, date, location, price, available_tickets, source_url, scraped_at
                FROM tickets
                ORDER BY scraped_at DESC, id DESC
                LIMIT ?
                """,
                (int(limit),),
            )
            return [dict(r) for r in cur.fetchall()]
