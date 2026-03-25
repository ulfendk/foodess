"""Tests for database initialisation."""

import sqlite3
import pytest
from foodess.db import get_connection, init_db


def make_conn():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def test_init_db_creates_tables():
    conn = make_conn()
    init_db(conn)
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    expected = {
        "food_groups", "foods", "nutrients", "food_nutrients",
        "recipes", "recipe_ingredients", "frida_import_log",
    }
    assert expected <= tables


def test_init_db_idempotent():
    conn = make_conn()
    init_db(conn)
    init_db(conn)  # second call must not raise
