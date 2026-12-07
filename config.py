import os

from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "select_from_meals")

# TLS for the database connection, e.g. for a hosted MySQL such as TiDB Cloud.
# Off unless DB_SSL is true. DB_SSL_CA is an optional path to a CA file;
# without it the system's trusted CA certificates are used.
DB_SSL = os.getenv("DB_SSL", "").strip().lower() in ("1", "true", "yes")
DB_SSL_CA = os.getenv("DB_SSL_CA") or None

# Signs the session cookie. Required; set it in .env.
SECRET_KEY = os.getenv("SECRET_KEY")
