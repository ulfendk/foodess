"""
DTU Frida Food Data importer.

The Frida dataset is available as an Excel spreadsheet from
https://frida.fooddata.dk/data (free download, requires email registration).

Expected Excel structure (as of Frida v5.x):
  Sheet "FoodGroup" : food group definitions
  Sheet "Parameter"  : nutrient/parameter definitions
  Main data sheet    : one row per food, first columns are food metadata,
                       remaining columns are nutrient values keyed by ParameterID

Usage:
    from foodess.frida import import_frida_excel
    import_frida_excel(conn, "path/to/frida.xlsx")
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

try:
    import openpyxl
    from openpyxl import load_workbook
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


# ---------------------------------------------------------------------------
# Column name normalisers
# ---------------------------------------------------------------------------

def _norm(name: Any) -> str:
    """Return a normalised (lower, stripped) column name."""
    return str(name or "").strip().lower()


def _find_col(headers: list[str], *candidates: str) -> int | None:
    """Return the 0-based index of the first matching candidate header."""
    norm_headers = [_norm(h) for h in headers]
    for candidate in candidates:
        c = candidate.lower()
        for i, h in enumerate(norm_headers):
            if h == c or h.startswith(c):
                return i
    return None


# ---------------------------------------------------------------------------
# Sheet readers
# ---------------------------------------------------------------------------

def _read_food_groups(wb) -> dict[int, str]:
    """Return {group_id: group_name} from the FoodGroup sheet."""
    groups: dict[int, str] = {}

    ws = None
    for name in wb.sheetnames:
        if "foodgroup" in name.lower().replace(" ", ""):
            ws = wb[name]
            break
    if ws is None:
        return groups

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return groups

    headers = [_norm(h) for h in rows[0]]
    id_col = _find_col(headers, "foodgroupid", "id", "groupid")
    name_col = _find_col(headers, "foodgroupname", "name_da", "name", "group")

    if id_col is None or name_col is None:
        # Try positional: first col = ID, second = name
        id_col, name_col = 0, 1

    for row in rows[1:]:
        try:
            gid = int(row[id_col])
            gname = str(row[name_col] or "").strip()
            if gid and gname:
                groups[gid] = gname
        except (TypeError, ValueError, IndexError):
            continue

    return groups


def _read_parameters(wb) -> list[dict]:
    """Return list of parameter dicts from the Parameter sheet."""
    params: list[dict] = []

    ws = None
    for name in wb.sheetnames:
        if "parameter" in name.lower():
            ws = wb[name]
            break
    if ws is None:
        return params

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return params

    headers = rows[0]
    norm_h = [_norm(h) for h in headers]

    id_col     = _find_col(norm_h, "parameterid", "id")
    name_col   = _find_col(norm_h, "parametername_da", "name_da", "name", "parametername")
    name_en_col = _find_col(norm_h, "parametername_en", "name_en", "englishname")
    unit_col   = _find_col(norm_h, "unit", "enhed")
    sort_col   = _find_col(norm_h, "sortorder", "sort")

    if id_col is None:
        id_col = 0
    if name_col is None:
        name_col = 1

    for row in rows[1:]:
        try:
            pid = int(row[id_col])
        except (TypeError, ValueError, IndexError):
            continue

        params.append({
            "id":       pid,
            "name":     str(row[name_col] or "").strip() if name_col is not None else "",
            "name_en":  str(row[name_en_col] or "").strip() if name_en_col is not None else None,
            "unit":     str(row[unit_col] or "").strip() if unit_col is not None else "g",
            "sort_order": int(row[sort_col] or 0) if sort_col is not None else 0,
        })

    return params


def _read_foods_and_values(wb) -> tuple[list[dict], list[dict]]:
    """
    Read the main data sheet.

    Returns:
        foods  : list of {id, name, name_en, food_group_id}
        values : list of {food_id, nutrient_id, value}
    """
    foods: list[dict] = []
    values: list[dict] = []

    # The main data sheet is usually the first sheet, or named "FoodData" / similar
    ws = None
    priority = []
    for name in wb.sheetnames:
        nl = name.lower().replace(" ", "")
        if nl in ("fooddata", "data", "frida", "foods", "fødevarer", "foodcomposition"):
            priority.insert(0, wb[name])
        elif "foodgroup" not in nl and "parameter" not in nl and "factor" not in nl:
            priority.append(wb[name])
    if priority:
        ws = priority[0]
    else:
        ws = wb.worksheets[0]

    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        return foods, values

    headers = rows[0]
    norm_h = [_norm(h) for h in headers]

    food_id_col   = _find_col(norm_h, "foodid", "id", "varenr")
    name_col      = _find_col(norm_h, "foodname_da", "name_da", "name", "varenavn")
    name_en_col   = _find_col(norm_h, "foodname_en", "name_en", "englishname")
    group_id_col  = _find_col(norm_h, "foodgroupid", "groupid", "group_id", "gruppe")

    if food_id_col is None:
        raise ValueError(
            "Cannot locate food ID column in main data sheet. "
            "Expected a column named 'FoodID', 'ID', or similar."
        )

    # Identify nutrient value columns: columns whose header is (or contains) an integer
    nutrient_cols: list[tuple[int, int]] = []  # (col_index, parameter_id)
    for i, h in enumerate(headers):
        try:
            pid = int(float(str(h).strip()))
            nutrient_cols.append((i, pid))
        except (ValueError, TypeError):
            pass

    for row in rows[1:]:
        try:
            food_id = int(float(str(row[food_id_col])))
        except (TypeError, ValueError, IndexError):
            continue

        name = str(row[name_col] or "").strip() if name_col is not None else f"Food {food_id}"
        name_en = str(row[name_en_col] or "").strip() if name_en_col is not None else None
        try:
            group_id = int(float(str(row[group_id_col]))) if group_id_col is not None else None
        except (TypeError, ValueError):
            group_id = None

        foods.append({
            "id":            food_id,
            "name":          name,
            "name_en":       name_en or None,
            "food_group_id": group_id,
        })

        for col_idx, param_id in nutrient_cols:
            try:
                raw = row[col_idx]
                if raw is None or str(raw).strip() in ("", "-", "N/A", "n/a"):
                    val = None
                else:
                    val = float(str(raw).replace(",", "."))
            except (TypeError, ValueError, IndexError):
                val = None
            values.append({"food_id": food_id, "nutrient_id": param_id, "value": val})

    return foods, values


# ---------------------------------------------------------------------------
# Main import function
# ---------------------------------------------------------------------------

def import_frida_excel(
    conn: sqlite3.Connection,
    xlsx_path: str | Path,
    frida_version: str = "unknown",
    replace: bool = False,
) -> dict[str, int]:
    """
    Import the Frida Excel spreadsheet into the database.

    Args:
        conn:           Open SQLite connection (must have foreign_keys ON).
        xlsx_path:      Path to the downloaded Frida .xlsx file.
        frida_version:  Human-readable version string, e.g. "5.5".
        replace:        If True, delete all existing Frida data before import.

    Returns:
        dict with counts: foods, nutrients, values.
    """
    if not OPENPYXL_AVAILABLE:
        raise ImportError("openpyxl is required: pip install openpyxl")

    xlsx_path = Path(xlsx_path)
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Frida Excel file not found: {xlsx_path}")

    wb = load_workbook(xlsx_path, read_only=True, data_only=True)

    groups     = _read_food_groups(wb)
    parameters = _read_parameters(wb)
    foods, values = _read_foods_and_values(wb)

    wb.close()

    cur = conn.cursor()

    if replace:
        cur.execute("DELETE FROM food_nutrients")
        cur.execute("DELETE FROM foods")
        cur.execute("DELETE FROM nutrients")
        cur.execute("DELETE FROM food_groups")

    # Insert food groups
    for gid, gname in groups.items():
        cur.execute(
            "INSERT OR REPLACE INTO food_groups (id, name) VALUES (?, ?)",
            (gid, gname),
        )

    # Insert nutrients / parameters
    for p in parameters:
        cur.execute(
            """INSERT OR REPLACE INTO nutrients (id, name, name_en, unit, sort_order)
               VALUES (:id, :name, :name_en, :unit, :sort_order)""",
            p,
        )

    # Insert foods
    for f in foods:
        cur.execute(
            """INSERT OR REPLACE INTO foods (id, name, name_en, food_group_id, frida_version)
               VALUES (:id, :name, :name_en, :food_group_id, :frida_version)""",
            {**f, "frida_version": frida_version},
        )

    # Batch-insert nutrient values
    cur.executemany(
        "INSERT OR REPLACE INTO food_nutrients (food_id, nutrient_id, value) VALUES (?, ?, ?)",
        [(v["food_id"], v["nutrient_id"], v["value"]) for v in values],
    )

    # Log the import
    cur.execute(
        """INSERT INTO frida_import_log (version, foods_count, notes)
           VALUES (?, ?, ?)""",
        (frida_version, len(foods), f"Imported from {xlsx_path.name}"),
    )

    conn.commit()

    return {"groups": len(groups), "nutrients": len(parameters), "foods": len(foods), "values": len(values)}


# ---------------------------------------------------------------------------
# Convenience: list foods / search
# ---------------------------------------------------------------------------

def search_foods(conn: sqlite3.Connection, query: str, limit: int = 20) -> list[sqlite3.Row]:
    """Full-text search on food names (Danish and English)."""
    pattern = f"%{query}%"
    return conn.execute(
        """SELECT f.id, f.name, f.name_en, fg.name AS food_group
           FROM foods f
           LEFT JOIN food_groups fg ON f.food_group_id = fg.id
           WHERE f.name LIKE ? OR f.name_en LIKE ?
           ORDER BY f.name
           LIMIT ?""",
        (pattern, pattern, limit),
    ).fetchall()


def get_food_nutrients(conn: sqlite3.Connection, food_id: int) -> list[sqlite3.Row]:
    """Return all nutrient values for a food item (per 100 g)."""
    return conn.execute(
        """SELECT n.id, n.name, n.name_en, n.unit, fn.value
           FROM food_nutrients fn
           JOIN nutrients n ON fn.nutrient_id = n.id
           WHERE fn.food_id = ?
           ORDER BY n.sort_order, n.name""",
        (food_id,),
    ).fetchall()
