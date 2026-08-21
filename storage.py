import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "seen_listings.db"


def _connect():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS seen_listings (
            dedupe_key TEXT PRIMARY KEY,
            source TEXT,
            tier INTEGER,
            title TEXT,
            price INTEGER,
            url TEXT,
            first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return conn


def filter_new(listings):
    """Return only the listings not already recorded. Does not mark them seen."""
    if not listings:
        return []
    with closing(_connect()) as conn:
        keys = [l.dedupe_key for l in listings]
        placeholders = ",".join("?" * len(keys))
        rows = conn.execute(
            f"SELECT dedupe_key FROM seen_listings WHERE dedupe_key IN ({placeholders})",
            keys,
        )
        seen = {row[0] for row in rows}
    return [l for l in listings if l.dedupe_key not in seen]


def mark_seen(listings):
    if not listings:
        return
    with closing(_connect()) as conn:
        conn.executemany(
            """INSERT OR IGNORE INTO seen_listings
               (dedupe_key, source, tier, title, price, url)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [(l.dedupe_key, l.source, l.tier, l.title, l.price, l.url) for l in listings],
        )
        conn.commit()
