from app.db import get_connection


def add_journal_entry(user_id, entry_date, content):
    """Helloo there! Add your daily journal entry."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO journal_entries (user_id, entry_date, content)
                VALUES (%s, %s, %s)
                """,
                (user_id, entry_date, content),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_journal_entries(user_id, entry_date):
    """Pick a journal entry from a specific day."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT entry_id, content, created_at
                FROM journal_entries
                WHERE user_id = %s AND entry_date = %s
                ORDER BY created_at DESC
                """,
                (user_id, entry_date),
            )
            return cur.fetchall()
    finally:
        conn.close()

