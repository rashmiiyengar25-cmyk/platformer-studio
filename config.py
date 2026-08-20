import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Change this in production — set the SECRET_KEY environment variable.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(basedir, "instance", "platformer_studio.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Passcode instructors use to view /admin. Change via env var in production.
    ADMIN_PASSCODE = os.environ.get("ADMIN_PASSCODE", "teacher123")

    # Needed for the "Get feedback" buttons. If unset, the app still runs —
    # feedback requests will just show a friendly "not configured" message.
    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 120  # 120 days
