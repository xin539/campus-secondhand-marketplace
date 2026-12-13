"""Application route blueprints, grouped by responsibility."""

from app.routes.auth import auth_bp
from app.routes.marketplace import marketplace_bp
from app.routes.account import account_bp

__all__ = ["auth_bp", "marketplace_bp", "account_bp"]
