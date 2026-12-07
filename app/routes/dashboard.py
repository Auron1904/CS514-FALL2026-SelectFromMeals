from datetime import date, timedelta

from flask import Blueprint, g, render_template, request

from app.routes.auth import login_required
from app.services import food_service, meal_service, user_service

bp = Blueprint("dashboard", __name__)

# (goal column, total column, label, unit) for the day view's progress bars.
GOAL_BARS = (
    ("calorie_goal", "calories", "Calories", "kcal"),
    ("protein_goal_g", "protein_g", "Protein", "g"),
    ("carbs_goal_g", "carbs_g", "Carbs", "g"),
    ("fat_goal_g", "fat_g", "Fat", "g"),
)


def goal_progress(goals, totals):
    """One entry per goal that is set, pairing it with the day's total
    (0 if nothing is logged). The totals come from the daily_totals view;
    this only works out the percentage for display."""
    progress = []
    for goal_col, total_col, label, unit in GOAL_BARS:
        goal = (goals or {}).get(goal_col)
        if goal is None:
            continue
        value = (totals or {}).get(total_col) or 0
        pct = float(value) / float(goal) * 100
        progress.append({
            "label": label,
            "unit": unit,
            "value": float(value),
            "goal": float(goal),
            "pct": pct,
            "over": float(value) > float(goal),
        })
    return progress


@bp.route("/")
def home():
    food_count = food_service.count_foods()
    today = None
    if g.user:
        # Logged-in home: today's totals against goals, same data as the diary.
        data = meal_service.get_day(g.user["user_id"], date.today())
        goals = user_service.get_goals(g.user["user_id"])
        today = {
            "day": date.today().isoformat(),
            "totals": data["totals"],
            "meals": data["meals"],
            "progress": goal_progress(goals, data["totals"]),
        }
    return render_template("dashboard/home.html", food_count=food_count, today=today)


@bp.route("/day")
@login_required
def day_view():
    try:
        day = date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        day = date.today()

    data = meal_service.get_day(g.user["user_id"], day)
    goals = user_service.get_goals(g.user["user_id"])
    # Food names per meal, so the diary shows what was eaten. A day has a
    # handful of meals, so one get_meal call each is cheap.
    foods = {}
    for meal in data["meals"]:
        detail = meal_service.get_meal(meal["meal_id"], g.user["user_id"])
        foods[meal["meal_id"]] = [e["name"] for e in detail["entries"]] if detail else []
    return render_template(
        "dashboard/day.html",
        day=day.isoformat(),
        day_date=day,
        today=date.today(),
        prev_day=(day - timedelta(days=1)).isoformat(),
        next_day=(day + timedelta(days=1)).isoformat(),
        totals=data["totals"],
        meals=data["meals"],
        foods=foods,
        progress=goal_progress(goals, data["totals"]),
    )