# SELECT * FROM Meals

Calorie & macronutrient tracker · CS 514 Project

Group Presentation Team: Jasmine, Aaron, Maggie, Ali

Project Overview: We have created a database that allows the user to track their calories, macronutrients,
and manage their health by keeping track of what they eat.

Technology Used: Python 3.11+, Flask, MySQL, PyMySQL (raw SQL, no ORM), Pandas, Jinja2, Bootstrap 5, Chart.js

## Features

- Accounts: register, log in and log out (passwords are stored hashed)
- Food search over 7,409 foods, with calories, protein, carbs and fat per 100 g
- Log meals (breakfast, lunch, dinner or snack) made of foods and gram amounts
- Edit and delete meals; each save runs as one transaction, so it fully succeeds or changes nothing
- Diary with totals for each meal and for the whole day
- Daily goals for calories, protein, carbs and fat, with progress shown on each day
- Insights page with charts of the last 7 or 30 days

## Requirements

- Python 3.11 or newer
- MySQL 8 (or compatible) running locally
- Git

The app loads Bootstrap, Bootstrap Icons and Chart.js from a CDN, so the browser needs internet access.

## Run it

Run every command from the repo folder.

1. Clone the repo and open the folder:

   ```bash
   git clone https://github.com/Auron1904/CS514-FALL2026-SelectFromMeals.git
   cd CS514-FALL2026-SelectFromMeals
   ```

2. Create and activate a virtual environment:

   ```powershell
   # Windows PowerShell
   python -m venv venv
   venv\Scripts\activate
   ```

   ```bash
   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

   If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.

3. Install the packages:

   ```bash
   pip install -r requirements.txt
   ```

4. Create `.env` from the example (`copy .env.example .env` on Windows, `cp .env.example .env` on macOS/Linux), then edit it:

   | Variable | Meaning |
   |---|---|
   | `DB_HOST` | MySQL server address; `localhost` for a local install |
   | `DB_PORT` | MySQL port; `3306` by default |
   | `DB_USER` | Your MySQL user name, e.g. `root` |
   | `DB_PASSWORD` | That user's MySQL password |
   | `DB_NAME` | Leave as `select_from_meals`; the SQL scripts create and use that name |
   | `SECRET_KEY` | Long random string that signs the login cookie; required |

   Generate a `SECRET_KEY` and paste it in:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

5. Build the database by running these four scripts in exactly this order. **Warning:** `schema.sql` drops and recreates all tables, so it deletes any existing data.

   Command line (enter your MySQL password at each prompt):

   ```bash
   mysql -u <user> -p < database/schema.sql
   mysql -u <user> -p < database/views.sql
   mysql -u <user> -p < database/migrations/001_add_password_hash.sql
   mysql -u <user> -p < database/migrations/002_add_goals.sql
   ```

   MySQL Workbench: for each file in the same order, choose File > Open SQL Script, then click the lightning bolt to run the whole script.

6. Load the foods:

   ```bash
   python -m database.load_foods
   ```

   Expected output: `Loaded 7409 foods.`

7. Start the app:

   ```bash
   python run.py
   ```

   Then open http://127.0.0.1:5000

8. Click Create account and register; no user is seeded. Then try it out: search a food, log a meal, and open the diary.

## Troubleshooting

| Error | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'flask'` (or another package) | The venv isn't active. Activate it (step 2), then run the command again. |
| `(1045, "Access denied for user ...")` | `DB_USER` or `DB_PASSWORD` in `.env` is wrong. |
| `(1049, "Unknown database 'select_from_meals'")` | `database/schema.sql` hasn't been run (step 5). |
| `(1054, "Unknown column 'password_hash' ...")`, or a goal column such as `calorie_goal` | A migration was skipped. Run `001_add_password_hash.sql` and `002_add_goals.sql` in order. |
| `The foods table already has rows, so nothing was loaded.` | The foods are already loaded. Nothing to do. |
| `RuntimeError: SECRET_KEY is not set.` | Add `SECRET_KEY` to `.env` (step 4). |

## Project structure

```
app/
  routes/      Flask blueprints: read requests and render pages
  services/    All SQL queries (PyMySQL, parameterized)
  templates/   Jinja2 pages
  static/      CSS, fonts and images
  analytics/   Builds the data for the insights page
database/      schema.sql, views.sql, migrations/ and the food loading scripts
data/          foods_clean.csv, the cleaned food list
docs/          Product overview
run.py         Starts the development server
```

Routes handle requests, services hold all the SQL, and templates render the pages.

## Credits

Food data comes from the Kaggle dataset [food nutrition dataset](https://www.kaggle.com/datasets/shrutisaxena/food-nutrition-dataset) by Shruti Saxena (license: Data files © Original Authors), cleaned with `database/clean_foods.py`.

## AI usage

Phase2: Claude: User authentication and creation. Frontend design overhaul from phase 1. 
