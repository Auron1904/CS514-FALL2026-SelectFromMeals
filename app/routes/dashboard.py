from datetime import date

from flask import Blueprint, g, render_template, request

from app.routes.auth import login_required
from app.services import food_service, meal_service

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def home():
    food_count = food_service.count_foods()
    return render_template("dashboard/home.html", food_count=food_count)


@bp.route("/day")
@login_required
def day_view():
    try:
        day = date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        day = date.today()

    data = meal_service.get_day(g.user["user_id"], day)
    return render_template(
        "dashboard/day.html",
        day=day.isoformat(),
        totals=data["totals"],
        meals=data["meals"],
    )