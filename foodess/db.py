"""Database initialisation and connection management."""

import sqlite3
from pathlib import Path


DEFAULT_DB_PATH = Path.home() / ".foodess" / "foodess.db"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Return a configured SQLite connection."""
    path = db_path or DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create all tables if they do not yet exist."""
    conn.executescript(
        """
        -- ---------------------------------------------------------------
        -- Frida food items
        -- ---------------------------------------------------------------
        CREATE TABLE IF NOT EXISTS food_groups (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS foods (
            id          INTEGER PRIMARY KEY,   -- Frida food ID
            name        TEXT    NOT NULL,
            name_en     TEXT,
            food_group_id INTEGER REFERENCES food_groups(id),
            frida_version TEXT
        );

        -- ---------------------------------------------------------------
        -- Nutrients (parameters in Frida terminology)
        -- ---------------------------------------------------------------
        CREATE TABLE IF NOT EXISTS nutrients (
            id          INTEGER PRIMARY KEY,   -- Frida parameter ID
            name        TEXT    NOT NULL,
            name_en     TEXT,
            unit        TEXT    NOT NULL,
            sort_order  INTEGER DEFAULT 0
        );

        -- ---------------------------------------------------------------
        -- Nutrition values: per 100 g edible part
        -- ---------------------------------------------------------------
        CREATE TABLE IF NOT EXISTS food_nutrients (
            food_id     INTEGER NOT NULL REFERENCES foods(id),
            nutrient_id INTEGER NOT NULL REFERENCES nutrients(id),
            value       REAL,          -- NULL = not analysed / not available
            PRIMARY KEY (food_id, nutrient_id)
        );

        -- ---------------------------------------------------------------
        -- Recipes
        -- ---------------------------------------------------------------
        CREATE TABLE IF NOT EXISTS recipes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            description TEXT,
            servings    REAL    NOT NULL DEFAULT 1  -- number of portions
        );

        -- ---------------------------------------------------------------
        -- Recipe ingredients
        -- ---------------------------------------------------------------
        CREATE TABLE IF NOT EXISTS recipe_ingredients (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id   INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
            food_id     INTEGER NOT NULL REFERENCES foods(id),
            amount_g    REAL    NOT NULL,  -- weight in grams
            note        TEXT               -- optional note, e.g. "finely chopped"
        );

        -- ---------------------------------------------------------------
        -- Frida import log
        -- ---------------------------------------------------------------
        CREATE TABLE IF NOT EXISTS frida_import_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            imported_at TEXT    NOT NULL DEFAULT (datetime('now')),
            version     TEXT,
            foods_count INTEGER,
            notes       TEXT
        );
        """
    )
    conn.commit()
