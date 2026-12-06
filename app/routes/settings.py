from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from app.routes.auth import login_required
from app.services import user_service

bp = Blueprint("settings", __name__)

MAX_CALORIE_GOAL = 20000
MAX_MACRO_GOAL_G = Decimal("2000")
ONE_DECIMAL = Decimal("0.1")

# (form field, label) for the optional macro goals, in display order.
MACRO_FIELDS = (
    ("protein_goal_g", "Protein"),
    ("carbs_goal_g", "Carbs"),
    ("fat_goal_g", "Fat"),
)


def parse_goals_form(form):
    """Returns (calorie_goal, protein_goal_g, carbs_goal_g, fat_goal_g), with
    None for a blank macro goal, or raises ValueError with a message that is
    safe to show the user."""
    raw = form["calorie_goal"].strip()
    if not raw:
        raise ValueError("Enter a daily calorie goal.")
    try:
        calorie_goal = int(raw)
    except ValueError:
        raise ValueError("The calorie goal must be a whole number.")
    if not 1 <= calorie_goal <= MAX_CALORIE_GOAL:
        raise ValueError(f"The calorie goal must be between 1 and {MAX_CALORIE_GOAL:,}.")

    macros = []
    for field, label in MACRO_FIELDS:
        raw = form[field].strip()
        if not raw:
            macros.append(None)
            continue
        try:
            value = Decimal(raw)
        except InvalidOperation:
            raise ValueError(f"The {label.lower()} goal must be a number of grams.")
        if not value.is_finite():
            raise ValueError(f"The {label.lower()} goal must be a number of grams.")
        value = value.quantize(ONE_DECIMAL, rounding=ROUND_HALF_UP)
        if not ONE_DECIMAL <= value <= MAX_MACRO_GOAL_G:
            raise ValueError(
                f"The {label.lower()} goal must be between 0.1 and {MAX_MACRO_GOAL_G:,} g."
            )
        macros.append(value)

    return (calorie_goal, *macros)


def format_goal(value):
    """A stored goal as a form value: '' for None, no trailing '.0'."""
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    return str(value)


@bp.route("/settings", methods=["GET", "POST"])
@login_required
def goals():
    user_id = g.user["user_id"]
    error = None

    if request.method == "POST":
        if request.form.get("action") == "clear":
            user_service.update_goals(user_id, None, None, None, None)
            flash("Your daily goals have been cleared.", "info")
            return redirect(url_for("settings.goals"))

        form = {
            field: request.form.get(field, "")
            for field in user_service.GOAL_COLUMNS
        }
        try:
            user_service.update_goals(user_id, *parse_goals_form(form))
            flash("Your daily goals have been saved.", "success")
            return redirect(url_for("dashboard.day_view"))
        except ValueError as problem:
            error = str(problem)

    stored = user_service.get_goals(user_id) or {}
    if request.method == "GET":
        form = {
            field: format_goal(stored.get(field))
            for field in user_service.GOAL_COLUMNS
        }

    # Only offer "Clear all goals" when there is something saved to clear.
    has_goals = any(stored.get(field) is not None for field in user_service.GOAL_COLUMNS)
    return render_template(
        "settings/goals.html",
        form=form,
        macro_fields=MACRO_FIELDS,
        has_goals=has_goals,
        error=error,
    )
