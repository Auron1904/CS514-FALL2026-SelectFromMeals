"""Reads the nutrition views into Pandas DataFrames for app/analytics.

The SQL stays here (routes and analytics never run queries). The nutrition
math itself is done by the meal_totals and daily_totals views; these
functions only select a user's rows for a date range.
"""
import re
import warnings

import pandas as pd
import pymysql

from app.db import get_connection

DAILY_COLUMNS = ["meal_date", "calories", "protein_g", "carbs_g", "fat_g"]
MEAL_COLUMNS = ["meal_date", "meal_type", "calories", "protein_g", "carbs_g", "fat_g"]

# Pandas warns that it only tests SQLAlchemy connections. The project uses
# plain PyMySQL (no ORM), which works for read_sql, so silence just that
# warning. This is set once here: warnings.catch_warnings() around each call
# would change the process-wide filters per request, which isn't thread-safe.
warnings.filterwarnings(
    "ignore",
    message=".*only supports SQLAlchemy.*",
    category=UserWarning,
    # pandas attributes the warning to the calling module, i.e. this one.
    module=re.escape(__name__),
)


def _read_sql(sql, params, columns):
    # read_sql needs tuple rows: with a DictCursor, pandas builds each row
    # from the dict's keys and every row comes back as the column names.
    conn = get_connection(cursorclass=pymysql.cursors.Cursor)
    try:
        df = pd.read_sql(sql, conn, params=params, coerce_float=True)
    finally:
        conn.close()
    if df.empty:
        return pd.DataFrame(columns=columns)
    return df


def get_daily_totals(user_id, start, end):
    """One row per logged day between start and end (inclusive) for the user,
    from the daily_totals view."""
    return _read_sql(
        """
        SELECT meal_date, calories, protein_g, carbs_g, fat_g
        FROM daily_totals
        WHERE user_id = %s AND meal_date BETWEEN %s AND %s
        ORDER BY meal_date
        """,
        (user_id, start, end),
        DAILY_COLUMNS,
    )


def get_meal_totals(user_id, start, end):
    """One row per meal between start and end (inclusive) for the user,
    from the meal_totals view."""
    return _read_sql(
        """
        SELECT meal_date, meal_type, calories, protein_g, carbs_g, fat_g
        FROM meal_totals
        WHERE user_id = %s AND meal_date BETWEEN %s AND %s
        ORDER BY meal_date
        """,
        (user_id, start, end),
        MEAL_COLUMNS,
    )
