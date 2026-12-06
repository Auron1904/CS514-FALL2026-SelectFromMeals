from datetime import date

from flask import Blueprint, g, render_template, request

from app.analytics import nutrition_stats
from app.routes.auth import login_required
from app.services import insights_service, user_service

bp = Blueprint("insights", __name__)

WINDOWS = (7, 30)


@bp.route("/insights")
@login_required
def insights():
    days = request.args.get("days", type=int)
    if days not in WINDOWS:
        days = WINDOWS[0]

    user_id = g.user["user_id"]
    start, end = nutrition_stats.date_window(days, date.today())
    daily_df = insights_service.get_daily_totals(user_id, start, end)
    meal_df = insights_service.get_meal_totals(user_id, start, end)
    goals = user_service.get_goals(user_id) or {}

    data = nutrition_stats.build_insights(
        daily_df, meal_df, days, end, calorie_goal=goals.get("calorie_goal")
    )
    return render_template("insights/index.html", data=data, windows=WINDOWS)
