import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(config_object="config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)

    # Ensure the instance folder exists before SQLite tries to create its
    # database file there. Empty folders aren't tracked by git, so this
    # can't be relied on to survive every upload method (e.g. dragging a
    # folder in GitHub's web UI can silently drop it) — creating it here
    # makes the app self-sufficient regardless of how it got deployed.
    os.makedirs(os.path.join(app.root_path, "..", "instance"), exist_ok=True)

    db.init_app(app)

    from app.studio import studio_bp
    app.register_blueprint(studio_bp)

    with app.app_context():
        db.create_all()

    return app
