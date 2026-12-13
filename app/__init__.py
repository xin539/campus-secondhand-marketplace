from pathlib import Path

from flask import Flask, send_from_directory
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
login_manager.login_view = "auth.login"
login_manager.login_message = "请先登录后再进行此操作。"
login_manager.login_message_category = "warning"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    upload_folder = Path(app.config["UPLOAD_FOLDER"]).resolve()
    upload_folder.mkdir(parents=True, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = str(upload_folder)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app.models import User
    from app.routes import auth_bp, marketplace_bp, account_bp
    from app.admin import admin_bp
    from app.commands import register_commands
    from app.demo_catalog import sample_photo

    for blueprint in (auth_bp, marketplace_bp, account_bp, admin_bp):
        app.register_blueprint(blueprint)
    register_commands(app)
    app.add_template_global(sample_photo)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            return None
        user = db.session.get(User, user_id)
        return user if user and user.is_active else None

    @app.get("/static/uploads/<path:filename>")
    def uploaded_image(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    return app
