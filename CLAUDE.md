# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Select From Meals is a CS 514 group project: a Flask + MySQL calorie and macronutrient tracker. Users log meals (breakfast/lunch/dinner/snack) made of foods with gram quantities, and see nutrition totals per meal and per day. Phase 1 (the prototype) is merged into `main`. Phase 2 work extends it. `docs/product-overview-and-instructions.md` lists the intended features, including edit/delete of meals, user accounts and a dashboard, not all of which exist yet.

## Rules

- Stack: Flask, PyMySQL with raw SQL (no ORM), Jinja2 templates styled with Bootstrap 5 (loaded from a CDN in `app/templates/base.html`). Don't add an ORM or a different front-end framework.
- Layering: routes → services → `app/db.py`. SQL goes only in `app/services/`, never in routes or templates.
- Always use parameterized queries (`%s` placeholders), never string-formatted SQL. Wrap any write that touches more than one table in a single transaction with commit/rollback.
- Don't edit `.env`. To add a setting, add it to `.env.example` and `config.py`.

## Setup and commands

Run everything from the repo root (scripts import `app` and `config` as top-level packages).

```bash
python -m venv venv && venv\Scripts\activate     # Windows
pip install -r requirements.txt
cp .env.example .env                              # then fill in DB_USER / DB_PASSWORD

# Database (MySQL). schema.sql DROPS and recreates all tables. Run views.sql after it.
mysql -u <user> -p < database/schema.sql
mysql -u <user> -p < database/views.sql
python -m database.load_foods                     # loads data/foods_clean.csv; no-op if foods already has rows

python run.py                                     # Flask dev server, debug=True, http://127.0.0.1:5000
```

`database/clean_foods.py` rebuilds `data/foods_clean.csv` from the raw Kaggle file `data/raw/food1.csv`. That raw file is not committed, so only run it if you have it. The cleaned CSV is committed and is the normal input.

There is no test suite yet (`tests/` is empty) and no linter configured.

## Architecture

The code has three layers, and each one only calls the layer below it:

- **`app/routes/`**: Flask blueprints (`dashboard`, `meals`), registered in `app/__init__.py:create_app`. Routes parse and validate request input, then call services and render Jinja templates in `app/templates/<blueprint>/`. Form validation raises `ValueError` with a message that is safe to show the user. The route catches it and re-renders the form with the error (see `parse_meal_form` in `app/routes/meals.py`).
- **`app/services/`**: all SQL lives here, written as raw parameterized queries through PyMySQL (no ORM). Each function opens its own connection with `app.db.get_connection()` and closes it in `finally`. Connections use `DictCursor`, so rows are dicts. Writes that touch several tables run as one transaction with commit/rollback (see `meal_service.create_meal`).
- **MySQL** (`database/schema.sql`, `database/views.sql`): the tables are `users`, `foods`, `meals`, and `meal_items`. `meal_items` cascades on meal delete.

Key conventions that span files:

- **Nutrition math is done in SQL, not Python.** Food macros are stored per 100 g. The totals are computed as `value * quantity_g / 100`. Per-meal and per-day totals come from the views `meal_totals` and `daily_totals` (the latter is built on the former). Prefer extending or reusing these views over recomputing in Python. If you change schema columns, update `views.sql` too.
- **Foods are referenced by exact name in forms.** The new-meal form offers food names from a datalist (`food_service.get_food_names`). `create_meal` looks up `food_id` by name, and raises `ValueError` (which rolls back the transaction) if the name is unknown.
- **Editing a meal replaces all its items.** `meal_service.update_meal` locks the meal (`SELECT … FOR UPDATE`), updates it, deletes its `meal_items` and re-inserts the submitted ones in one transaction. A meal must keep at least one item, because the views use inner joins and an empty meal would drop out of them. `delete_meal` deletes only the `meals` row and relies on `ON DELETE CASCADE` for its items.
- **There is no authentication yet.** The user is chosen from a dropdown (`user_service.get_users`). `app/routes/auth.py` and `app/analytics/nutrition_stats.py` are empty placeholders for phase 2.
- DB settings come from `.env` via `config.py` (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, default `select_from_meals`).
