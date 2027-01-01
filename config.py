import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# CREATE INSTANCE DIRECTORY
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)


class Config:

    # SECRET KEY
    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "development-secret-key-change-before-deployment"
    )

    # DATABASE CONFIGURATION
    DATABASE_URL = os.environ.get("DATABASE_URL")

    if DATABASE_URL:

        # Render PostgreSQL URL compatibility
        if DATABASE_URL.startswith("postgres://"):
            DATABASE_URL = DATABASE_URL.replace(
                "postgres://",
                "postgresql+psycopg2://",
                1
            )
        elif DATABASE_URL.startswith("postgresql://"):
            DATABASE_URL = DATABASE_URL.replace(
                "postgresql://",
                "postgresql+psycopg2://",
                1
            )

        SQLALCHEMY_DATABASE_URI = DATABASE_URL

    else:

        # LOCAL SQLITE DATABASE
        SQLALCHEMY_DATABASE_URI = (
            "sqlite:///" +
            str(INSTANCE_DIR / "food_ordering.db")
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # SESSION SECURITY
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # ENABLE HTTPS COOKIES IN PRODUCTION
    SESSION_COOKIE_SECURE = (
        os.environ.get("FLASK_ENV") == "production"
    )