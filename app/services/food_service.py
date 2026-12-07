from app.db import get_connection


def count_foods():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM foods")
            return cur.fetchone()["n"]
    finally:
        conn.close()

def search_foods(term, limit=50):
    """Foods whose name contains term, ignoring case: exact match first, then
    names that start with it, then the rest alphabetically.

    Compares LOWER(name) with the lowercased term instead of relying on the
    column's collation, so it behaves the same on MySQL and TiDB.
    """
    t = term.lower()
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT food_id, name, calories_per_100g, protein_g, carbs_g, fat_g
                FROM foods
                WHERE LOWER(name) LIKE %s
                ORDER BY LOWER(name) = %s DESC, LOWER(name) LIKE %s DESC, name
                LIMIT %s
                """,
                (f"%{t}%", t, f"{t}%", limit),
            )
            return cur.fetchall()
    finally:
        conn.close()

def get_food_names():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT name FROM foods ORDER BY name")
            return [row["name"] for row in cur.fetchall()]
    finally:
        conn.close()