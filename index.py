# Entrypoint for Vercel, which looks for a Flask instance named `app` in
# index.py. Locally, keep using `python run.py`.
from app import create_app

app = create_app()
