from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from app.routes.auth import login_required
from app.services import food_service, meal_service

bp = Blueprint("meals", __name__)

MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]
ITEM_ROWS = 5


@bp.route("/foods")
@login_required
def food_search():
    term = request.args.get("q", "").strip()
    foods = food_service.search_foods(term) if term else []
    return render_template("meals/foods.html", term=term, foods=foods)


def parse_meal_form(form):
    """Check the submitted form.

    Returns (meal_date, meal_type, items), or raises ValueError with a
    message that is safe to show the user. The meal's owner is always the
    logged-in user, never a value from the form.
    """
    try:
        meal_date = date.fromisoformat(form["meal_date"])
    except ValueError:
        raise ValueError("Enter a valid date.")

    if form["meal_type"] not in MEAL_TYPES:
        raise ValueError("Pick a meal type.")

    items = []
    for row in form["rows"]:
        name = row["name"].strip()
        grams_text = row["grams"].strip()
        if not name and not grams_text:
            continue  # blank row, skip it

        try:
            grams = Decimal(grams_text)
        except InvalidOperation:
            grams = Decimal(0)
        if not grams.is_finite():
            grams = Decimal(0)

        if not name or grams <= 0 or grams > 99999:
            raise ValueError("Each food needs a name and an amount between 0 and 99,999 grams.")
        items.append((name, grams))

    if not items:
        raise ValueError("Add at least one food.")

    return meal_date, form["meal_type"], items


def read_meal_form(request_form):
    """Copy the submitted meal form into the dict the template and parser use."""
    names = request_form.getlist("food_name")
    grams = request_form.getlist("grams")
    return {
        "meal_date": request_form.get("meal_date", ""),
        "meal_type": request_form.get("meal_type", ""),
        "rows": [{"name": n, "grams": g} for n, g in zip(names, grams)],
    }


def render_meal_form(template, form, error, **extra):
    return render_template(
        template,
        form=form,
        error=error,
        meal_types=MEAL_TYPES,
        food_names=food_service.get_food_names(),
        **extra,
    )


def format_grams(quantity):
    """Decimal('150.00') -> '150', Decimal('12.50') -> '12.5'."""
    return format(quantity.normalize(), "f")


@bp.route("/meals/new", methods=["GET", "POST"])
@login_required
def new_meal():
    form = {
        "meal_date": date.today().isoformat(),
        "meal_type": "breakfast",
        "rows": [{"name": "", "grams": ""} for _ in range(ITEM_ROWS)],
    }
    error = None

    if request.method == "POST":
        form = read_meal_form(request.form)
        try:
            meal_date, meal_type, items = parse_meal_form(form)
            meal_id = meal_service.create_meal(g.user["user_id"], meal_date, meal_type, items)
            flash(f"Your {meal_type} was saved.", "success")
            return redirect(url_for("meals.meal_detail", meal_id=meal_id))
        except ValueError as problem:
            error = str(problem)

    return render_meal_form("meals/new.html", form, error)


@bp.route("/meals/<int:meal_id>/edit", methods=["GET", "POST"])
@login_required
def edit_meal(meal_id):
    user_id = g.user["user_id"]
    error = None

    if request.method == "POST":
        form = read_meal_form(request.form)
        try:
            meal_date, meal_type, items = parse_meal_form(form)
            meal_service.update_meal(meal_id, user_id, meal_date, meal_type, items)
            flash("Your changes were saved.", "success")
            return redirect(url_for("meals.meal_detail", meal_id=meal_id))
        except LookupError:
            abort(404)
        except ValueError as problem:
            error = str(problem)
    else:
        meal = meal_service.get_meal_for_edit(meal_id, user_id)
        if meal is None:
            abort(404)  # missing or someone else's
        rows = [
            {"name": item["name"], "grams": format_grams(item["quantity_g"])}
            for item in meal["items"]
        ]
        form = {
            "meal_date": meal["meal_date"].isoformat(),
            "meal_type": meal["meal_type"],
            "rows": rows,
        }

    # Drop empty rows, then leave at least 2 for adding foods.
    form["rows"] = [r for r in form["rows"] if r["name"].strip() or r["grams"].strip()]
    blanks = max(2, ITEM_ROWS - len(form["rows"]))
    form["rows"] += [{"name": "", "grams": ""} for _ in range(blanks)]

    return render_meal_form("meals/edit.html", form, error, meal_id=meal_id)


@bp.route("/meals/<int:meal_id>/delete", methods=["POST"])
@login_required
def delete_meal(meal_id):
    user_id = g.user["user_id"]
    meal = meal_service.get_meal_for_edit(meal_id, user_id)
    if meal is None or not meal_service.delete_meal(meal_id, user_id):
        abort(404)  # missing or someone else's
    flash(f"Your {meal['meal_type']} was deleted.", "success")
    return redirect(url_for("dashboard.day_view", date=meal["meal_date"].isoformat()))


@bp.route("/meals/<int:meal_id>")
@login_required
def meal_detail(meal_id):
    meal = meal_service.get_meal(meal_id, g.user["user_id"])
    if meal is None:
        abort(404)  # missing or someone else's
    return render_template("meals/detail.html", meal=meal)