import pymysql
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_connection


def get_user(user_id):
    """The user's public fields, or None."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT user_id, username, email FROM users WHERE user_id = %s",
                (user_id,),
            )
            return cur.fetchone()
    finally:
        conn.close()


def create_user(username, email, password):
    """Add a user with a hashed password and return the new user_id.

    Raises ValueError if the username or email is already taken.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
                (username, email, generate_password_hash(password)),
            )
            user_id = cur.lastrowid
        conn.commit()
        return user_id
    except pymysql.err.IntegrityError:
        conn.rollback()
        raise ValueError("That username or email is already taken.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def authenticate(username, password):
    """The user if the username and password match, otherwise None.

    A user with no password set (password_hash is NULL) can't log in.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT user_id, username, email, password_hash FROM users WHERE username = %s",
                (username,),
            )
            user = cur.fetchone()
    finally:
        conn.close()

    if user is None or user["password_hash"] is None:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    del user["password_hash"]
    return user



GOAL_COLUMNS = ("calorie_goal", "protein_goal_g", "carbs_goal_g", "fat_goal_g")


def get_goals(user_id):
    """The user's daily goals as a dict of the GOAL_COLUMNS; a goal that
    isn't set is None. Returns None if the user doesn't exist."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT calorie_goal, protein_goal_g, carbs_goal_g, fat_goal_g
                FROM users
                WHERE user_id = %s
                """,
                (user_id,),
            )
            return cur.fetchone()
    finally:
        conn.close()


def update_goals(user_id, calorie_goal, protein_goal_g, carbs_goal_g, fat_goal_g):
    """Replace the user's daily goals. Pass None to clear a goal."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET calorie_goal = %s, protein_goal_g = %s, carbs_goal_g = %s, fat_goal_g = %s
                WHERE user_id = %s
                """,
                (calorie_goal, protein_goal_g, carbs_goal_g, fat_goal_g, user_id),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
