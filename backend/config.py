import os
import secrets
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))


def _database_uri() -> str:
    configured_uri = os.getenv("DATABASE_URL")
    if configured_uri:
        return configured_uri.replace("mysql://", "mysql+pymysql://", 1)

    user = quote_plus(os.getenv("DB_USER", "root"))
    password = quote_plus(os.getenv("DB_PASSWORD", ""))
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "3306")
    name = quote_plus(os.getenv("DB_NAME", "blood_bank_db"))
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(32)
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(32)
    SQLALCHEMY_DATABASE_URI = _database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    LOW_STOCK_THRESHOLD = int(os.getenv("LOW_STOCK_THRESHOLD", "5"))
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024
    PROFILE_IMAGE_MAX_BYTES = 5 * 1024 * 1024
    PROFILE_UPLOAD_FOLDER = os.getenv(
        "PROFILE_UPLOAD_FOLDER",
        str(Path(__file__).parent / "uploads" / "profiles"),
    )
    OSM_OVERPASS_URL = os.getenv("OSM_OVERPASS_URL", "https://overpass-api.de/api/interpreter")
    OSM_NOMINATIM_URL = os.getenv("OSM_NOMINATIM_URL", "https://nominatim.openstreetmap.org")
    OSM_USER_AGENT = os.getenv("OSM_USER_AGENT", "BloodBankManagementSystem/1.0")


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-only-secret-for-local-unit-tests"
    JWT_SECRET_KEY = "test-only-jwt-secret-for-local-unit-tests"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    RATELIMIT_ENABLED = False
    LOW_STOCK_THRESHOLD = 5
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024
    PROFILE_IMAGE_MAX_BYTES = 5 * 1024 * 1024
    PROFILE_UPLOAD_FOLDER = None
    OSM_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
    OSM_NOMINATIM_URL = "https://nominatim.openstreetmap.org"
    OSM_USER_AGENT = "BloodBankManagementSystemTests/1.0"
