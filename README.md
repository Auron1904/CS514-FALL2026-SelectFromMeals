CALORIE & MACRONUTRIENTS TRACKER | CS 514 Project

Group Presentation Team: Jasmine, Aaron, Maggie, Ali
Project Overview: We have created a database that allows the user to track their calories, macronutrients, 
and manage their health by keeping track of what they eat.
Technology Used: MySQL


Setup (run from the repo root):
1. pip install -r requirements.txt
2. Copy .env.example to .env and fill in DB_USER, DB_PASSWORD and SECRET_KEY
   (generate a key with: python -c "import secrets; print(secrets.token_hex(32))")
3. mysql -u <user> -p < database/schema.sql
4. mysql -u <user> -p < database/views.sql
5. Run the migrations in order:
   mysql -u <user> -p < database/migrations/001_add_password_hash.sql
   mysql -u <user> -p < database/migrations/002_add_goals.sql
6. python -m database.load_foods
7. python run.py, then open http://127.0.0.1:5000 and register an account

On an existing database, run only the migrations from step 5 that you haven't run yet.
