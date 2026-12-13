import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "local-preview-only-change-before-deployment")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://campus_app:replace-me@127.0.0.1:3306/campus_market?charset=utf8mb4",
    )
    MAX_CONTENT_LENGTH = 7 * 1024 * 1024
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER") or str(ROOT / "app" / "static" / "uploads")
    MAX_IMAGE_BYTES = 2 * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png"}
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
