from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "clinical_ops.db"


@contextmanager
def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    finally:
        db.close()


def initialize() -> None:
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS patients (
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, age INTEGER NOT NULL,
          heart_rate REAL, resp_rate REAL, temp_c REAL, systolic_bp REAL,
          wbc REAL, lactate REAL, spo2 REAL
        );
        CREATE TABLE IF NOT EXISTS appointments (
          id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id INTEGER NOT NULL,
          scheduled_for TEXT NOT NULL, reason TEXT NOT NULL, urgency TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lab_orders (
          id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id INTEGER NOT NULL,
          test_name TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'ordered'
        );
        """)


def seed() -> None:
    initialize()
    rows = [
        (1, "Avery Jones", 34, 72, 15, 36.8, 121, 6.1, 1.0, 98),
        (2, "Morgan Lee", 67, 88, 19, 37.2, 112, 9.8, 1.8, 95),
        (3, "Riley Patel", 55, 96, 22, 37.8, 105, 12.4, 2.5, 93),
        (4, "Jordan Chen", 73, 118, 29, 39.1, 88, 17.2, 4.6, 89),
        (5, "Casey Smith", 44, 81, 17, 36.9, 119, 7.2, 1.2, 97),
        (6, "Taylor Brown", 62, 103, 24, 38.2, 101, 14.1, 3.1, 92),
    ]
    with connect() as db:
        db.executemany("INSERT OR REPLACE INTO patients VALUES (?,?,?,?,?,?,?,?,?,?)", rows)

