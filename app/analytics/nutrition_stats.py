"""Nutrition statistics computed with Pandas.

The functions here take the DataFrames that app/services/insights_service.py
reads from the daily_totals and meal_totals views. They do no database access
and return plain Python values (no NaN, dates as ISO strings) so the result
can go straight into a template with |tojson.
"""
from datetime import timedelta

import pandas as pd

KCAL_PER_G = {"protein_g": 4, "carbs_g": 4, "fat_g": 9}
MACRO_LABELS = {"protein_g": "Protein", "carbs_g": "Carbs", "fat_g": "Fat"}
NUMERIC_COLUMNS = ["calories", "protein_g", "carbs_g", "fat_g"]
MEAL_TYPE_ORDER = ["breakfast", "lunch", "dinner", "snack"]


def _clean(df):
    """A copy with meal_date as a Timestamp and the nutrition columns as floats."""
    df = df.copy()
    df["meal_date"] = pd.to_datetime(df["meal_date"])
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
    return df


def date_window(days, today):
    """(start, end) dates for the last `days` days, ending today."""
    return today - timedelta(days=days - 1), today


def daily_calorie_series(daily_df, start, end):
    """Calories for every date from start to end. A day with nothing logged is
    None rather than 0, so it shows as a gap and doesn't read as a 0 kcal day."""
    index = pd.date_range(start, end, freq="D")
    if daily_df.empty:
        calories = pd.Series(float("nan"), index=index)
    else:
        calories = _clean(daily_df).set_index("meal_date")["calories"].reindex(index)
    return {
        "labels": [d.date().isoformat() for d in index],
        "calories": [None if pd.isna(v) else round(float(v), 1) for v in calories],
    }


def average_macros(daily_df):
    """Mean calories and macros per logged day, or None if no days are logged."""
    if daily_df.empty:
        return None
    means = _clean(daily_df)[NUMERIC_COLUMNS].mean()
    return {col: round(float(means[col]), 1) for col in NUMERIC_COLUMNS}


def macro_split(averages):
    """Each macro's share of calories, using 4 kcal/g for protein and carbs and
    9 kcal/g for fat. The percentages are of the sum of those three, so they
    add up to 100. None if there are no averages or they are all zero."""
    if not averages:
        return None
    kcal = {col: averages[col] * factor for col, factor in KCAL_PER_G.items()}
    total = sum(kcal.values())
    if total <= 0:
        return None
    return [
        {
            "label": MACRO_LABELS[col],
            "grams": averages[col],
            "kcal": round(kcal[col], 1),
            "pct": round(kcal[col] / total * 100, 1),
        }
        for col in KCAL_PER_G
    ]


def meal_type_breakdown(meal_df):
    """Per meal type: how many meals were logged and their average calories."""
    if meal_df.empty:
        return []
    grouped = _clean(meal_df).groupby("meal_type")["calories"].agg(["count", "mean"])
    order = [t for t in MEAL_TYPE_ORDER if t in grouped.index]
    order += [t for t in grouped.index if t not in order]
    return [
        {
            "meal_type": meal_type,
            "meals": int(grouped.loc[meal_type, "count"]),
            "avg_calories": round(float(grouped.loc[meal_type, "mean"]), 1),
        }
        for meal_type in order
    ]


def build_insights(daily_df, meal_df, days, today, calorie_goal=None):
    """Everything the /insights page shows for a window of `days` days ending
    today. daily_df and meal_df must already be limited to that window."""
    start, end = date_window(days, today)
    averages = average_macros(daily_df)
    return {
        "days": days,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "days_logged": int(daily_df["meal_date"].nunique()) if not daily_df.empty else 0,
        "series": daily_calorie_series(daily_df, start, end),
        "calorie_goal": float(calorie_goal) if calorie_goal is not None else None,
        "averages": averages,
        "split": macro_split(averages),
        "by_meal_type": meal_type_breakdown(meal_df),
    }
