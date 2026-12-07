from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, g, jsonify, redirect, render_template, request, url_for

from app.routes.auth import login_required
from app.services import food_service, meal_service

bp = Blueprint("meals", __name__)

MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]
ITEM_ROWS = 5
MORE_ROWS = 3  # blank rows added by the form's "Add more rows" button


@bp.route("/foods")
@login_required
def food_search():
    term = request.args.get("q", "").strip()
    foods = ranked_foods(term, 50) if term else []
    return render_template("meals/foods.html", term=term, foods=foods)


def ranked_foods(term, limit):
    """Foods whose name contains term: exact match first, then names that
    start with it, then the rest alphabetically."""
    t = term.lower()
    rows = sorted(
        food_service.search_foods(term, limit=200),
        key=lambda r: (r["name"].lower() != t, not r["name"].lower().startswith(t), r["name"]),
    )
    return rows[:limit]


@bp.route("/foods/suggest")
@login_required
def food_suggest():
    """Food names matching ?q=, with their per-100 g values, for the meal
    form's type-ahead. Replaces shipping every food name with the page."""
    term = request.args.get("q", "").strip()
    if len(term) < 2:
        return jsonify([])
    rows = ranked_foods(term, 12)
    return jsonify([
        {
            "name": row["name"],
            "kcal": float(row["calories_per_100g"] or 0),
            "protein": float(row["protein_g"] or 0),
            "carbs": float(row["carbs_g"] or 0),
            "fat": float(row["fat_g"] or 0),
        }
        for row in rows
    ])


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


def find_problem_rows(rows):
    """After a failed save, work out which rows to mark and what to suggest.

    Returns {row index: [suggested food names]} for rows whose food is not
    in the database (the list may be empty), and an empty list for rows
    with a missing name or a bad amount.
    """
    known = set(food_service.get_food_names())
    problems = {}
    for i, row in enumerate(rows):
        name = row["name"].strip()
        grams_text = row["grams"].strip()
        if not name and not grams_text:
            continue
        try:
            grams = Decimal(grams_text)
            bad_amount = not grams.is_finite() or grams <= 0 or grams > 99999
        except InvalidOperation:
            bad_amount = True
        if name and name not in known:
            matches = ranked_foods(name, 5)
            if not matches and " " in name:
                matches = ranked_foods(name.split()[0], 5)
            problems[i] = [m["name"] for m in matches]
        elif not name or bad_amount:
            problems[i] = []
    return problems


def render_meal_form(template, form, error, **extra):
    problems = find_problem_rows(form["rows"]) if error else {}
    return render_template(
        template,
        form=form,
        error=error,
        meal_types=MEAL_TYPES,
        problems=problems,
        **extra,
    )


def add_more_rows(form):
    """Handle the form's no-JS "Add more rows" button: keep what was typed
    and append blank rows. Returns True if the button was pressed."""
    if request.form.get("action") != "more":
        return False
    form["rows"] += [{"name": "", "grams": ""} for _ in range(MORE_ROWS)]
    return True


def format_grams(quantity):
    """Decimal('150.00') -> '150', Decimal('12.50') -> '12.5'."""
    return format(quantity.normalize(), "f")


@bp.route("/meals/new", methods=["GET", "POST"])
@login_required
def new_meal():
    # The diary links here with ?date= and the food search with ?food=,
    # so the form opens on the right day and with the food filled in.
    try:
        meal_date = date.fromisoformat(request.args.get("date", ""))
    except ValueError:
        meal_date = date.today()
    meal_type = request.args.get("type", "")
    rows = [{"name": "", "grams": ""} for _ in range(ITEM_ROWS)]
    rows[0]["name"] = request.args.get("food", "").strip()[:255]
    form = {
        "meal_date": meal_date.isoformat(),
        "meal_type": meal_type if meal_type in MEAL_TYPES else "breakfast",
        "rows": rows,
    }
    error = None

    if request.method == "POST":
        form = read_meal_form(request.form)
        if add_more_rows(form):
            return render_meal_form("meals/new.html", form, error)
        try:
            meal_date, meal_type, items = parse_meal_form(form)
            meal_id = meal_service.create_meal(g.user["user_id"], meal_date, meal_type, items)
            flash(f"Your {meal_type} was saved.", "success")
            # Back to the diary, where the day's standing against goals is.
            return redirect(url_for("dashboard.day_view", date=meal_date.isoformat(),
                                    _anchor=f"meal-{meal_id}"))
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
        if add_more_rows(form):
            return render_meal_form("meals/edit.html", form, error, meal_id=meal_id)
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