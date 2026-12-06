from app.db import get_connection


def _insert_items(cur, meal_id, items):
    """Add (food_name, grams) pairs to a meal, inside the caller's transaction.

    Raises ValueError if a food name is unknown; the caller rolls back.
    """
    for food_name, grams in items:
        cur.execute("SELECT food_id FROM foods WHERE name = %s", (food_name,))
        food = cur.fetchone()
        if food is None:
            raise ValueError(f'"{food_name}" is not in the food list.')
        cur.execute(
            "INSERT INTO meal_items (meal_id, food_id, quantity_g) VALUES (%s, %s, %s)",
            (meal_id, food["food_id"], grams),
        )


def create_meal(user_id, meal_date, meal_type, items):
    """Save a meal and all of its foods, or save nothing.

    items is a list of (food_name, grams) pairs.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO meals (user_id, meal_date, meal_type) VALUES (%s, %s, %s)",
                (user_id, meal_date, meal_type),
            )
            meal_id = cur.lastrowid
            _insert_items(cur, meal_id, items)
        conn.commit()
        return meal_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_meal(meal_id, user_id, meal_date, meal_type, items):
    """Replace a meal's details and all of its foods, or change nothing.

    Only the meal's owner (user_id) can change it. Raises LookupError if the
    meal does not exist or belongs to someone else, ValueError for an unknown food.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Lock the row; also tells us the meal exists (UPDATE's rowcount is 0
            # when nothing changed, so it can't be used for that).
            cur.execute(
                "SELECT meal_id FROM meals WHERE meal_id = %s AND user_id = %s FOR UPDATE",
                (meal_id, user_id),
            )
            if cur.fetchone() is None:
                raise LookupError(f"Meal {meal_id} not found for this user.")

            cur.execute(
                "UPDATE meals SET meal_date = %s, meal_type = %s WHERE meal_id = %s",
                (meal_date, meal_type, meal_id),
            )
            cur.execute("DELETE FROM meal_items WHERE meal_id = %s", (meal_id,))
            _insert_items(cur, meal_id, items)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_meal(meal_id, user_id):
    """Delete one of the user's meals. Its meal_items rows go with it via
    ON DELETE CASCADE.

    Returns True if a meal was deleted (False if missing or someone else's).
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            deleted = cur.execute(
                "DELETE FROM meals WHERE meal_id = %s AND user_id = %s",
                (meal_id, user_id),
            )
        conn.commit()
        return deleted > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_meal_for_edit(meal_id, user_id):
    """The user's meal as raw values for filling in the edit form, or None
    if it doesn't exist or belongs to someone else."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT meal_id, user_id, meal_date, meal_type
                FROM meals
                WHERE meal_id = %s AND user_id = %s
                """,
                (meal_id, user_id),
            )
            meal = cur.fetchone()
            if meal is None:
                return None

            cur.execute(
                """
                SELECT f.name, mi.quantity_g
                FROM meal_items mi
                JOIN foods f ON f.food_id = mi.food_id
                WHERE mi.meal_id = %s
                ORDER BY mi.meal_item_id
                """,
                (meal_id,),
            )
            meal["items"] = cur.fetchall()
            return meal
    finally:
        conn.close()


def get_meal(meal_id, user_id):
    """The user's meal with its foods and totals, or None if it doesn't exist
    or belongs to someone else."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT m.meal_id, m.user_id, m.meal_date, m.meal_type, u.username
                FROM meals m
                JOIN users u ON u.user_id = m.user_id
                WHERE m.meal_id = %s AND m.user_id = %s
                """,
                (meal_id, user_id),
            )
            meal = cur.fetchone()
            if meal is None:
                return None

            cur.execute(
                """
                SELECT f.name,
                       mi.quantity_g,
                       ROUND(f.calories_per_100g * mi.quantity_g / 100, 1) AS calories,
                       ROUND(f.protein_g * mi.quantity_g / 100, 1) AS protein_g,
                       ROUND(f.carbs_g * mi.quantity_g / 100, 1) AS carbs_g,
                       ROUND(f.fat_g * mi.quantity_g / 100, 1) AS fat_g
                FROM meal_items mi
                JOIN foods f ON f.food_id = mi.food_id
                WHERE mi.meal_id = %s
                ORDER BY mi.meal_item_id
                """,
                (meal_id,),
            )
            meal["entries"] = cur.fetchall()

            cur.execute(
                """
                SELECT calories, protein_g, carbs_g, fat_g
                FROM meal_totals
                WHERE meal_id = %s
                """,
                (meal_id,),
            )
            meal["totals"] = cur.fetchone()
            return meal
    finally:
        conn.close()


def get_day(user_id, meal_date):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT meals, calories, protein_g, carbs_g, fat_g
                FROM daily_totals
                WHERE user_id = %s AND meal_date = %s
                """,
                (user_id, meal_date),
            )
            totals = cur.fetchone()

            cur.execute(
                """
                SELECT meal_id, meal_type, item_count, calories, protein_g, carbs_g, fat_g
                FROM meal_totals
                WHERE user_id = %s AND meal_date = %s
                ORDER BY meal_type, meal_id
                """,
                (user_id, meal_date),
            )
            meals = cur.fetchall()

            return {"totals": totals, "meals": meals}
    finally:
        conn.close()