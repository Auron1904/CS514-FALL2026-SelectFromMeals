import functools
import re
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.services import user_service

bp = Blueprint("auth", __name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,50}$")
MIN_PASSWORD_LENGTH = 8


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = user_service.get_user(user_id) if user_id is not None else None
    if user_id is not None and g.user is None:
        session.clear()  # the account no longer exists


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            # Only come back to pages you can GET; a POST-only URL would 405.
            next_url = request.full_path.rstrip("?") if request.method == "GET" else None
            return redirect(url_for("auth.login", next=next_url))
        return view(**kwargs)

    return wrapped


def safe_next(target):
    """Only follow redirects to a path on this site (no scheme or host)."""
    if not target:
        return None
    if not target.startswith("/") or target.startswith("//") or "\\" in target:
        return None  # browsers read "//host" and "/\host" as another site
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return None
    return target


def log_in(user_id):
    session.clear()
    session["user_id"] = user_id


def parse_register_form(form):
    """Returns (username, email, password), or raises ValueError with a
    message that is safe to show the user."""
    username = form["username"].strip()
    email = form["email"].strip()
    password = form["password"]

    if not USERNAME_RE.match(username):
        raise ValueError("Username must be 3 to 50 letters, digits or underscores.")
    if len(email) > 100 or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise ValueError("Enter a valid email address.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if password != form["confirm"]:
        raise ValueError("The passwords don't match.")
    return username, email, password


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user is not None:
        return redirect(url_for("dashboard.day_view"))

    form = {"username": "", "email": ""}
    error = None

    if request.method == "POST":
        form = {
            "username": request.form.get("username", ""),
            "email": request.form.get("email", ""),
            "password": request.form.get("password", ""),
            "confirm": request.form.get("confirm", ""),
        }
        try:
            username, email, password = parse_register_form(form)
            user_id = user_service.create_user(username, email, password)
            log_in(user_id)
            flash(f"Welcome, {username}! Your account is ready.", "success")
            return redirect(url_for("dashboard.day_view"))
        except ValueError as problem:
            error = str(problem)

    return render_template("auth/register.html", form=form, error=error)


@bp.route("/login", methods=["GET", "POST"])
def login():
    next_url = safe_next(request.values.get("next"))
    if g.user is not None:
        return redirect(next_url or url_for("dashboard.day_view"))

    username = ""
    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        user = user_service.authenticate(username, request.form.get("password", ""))
        if user is None:
            error = "Invalid username or password."
        else:
            log_in(user["user_id"])
            return redirect(next_url or url_for("dashboard.day_view"))

    return render_template("auth/login.html", username=username, next=next_url, error=error)


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("dashboard.home"))
