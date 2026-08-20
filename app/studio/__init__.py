from flask import Blueprint

studio_bp = Blueprint("studio", __name__, template_folder="../templates")

from app.studio import routes  # noqa: E402,F401
