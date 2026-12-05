import os
from pathlib import Path


class Config:
    JSON_SORT_KEYS = os.environ.get("JSON_SORT_KEYS") == "True"
    SECRET_KEY = os.environ.get("SECRET_KEY")
    JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
    JWT_EXPIRATION = os.environ.get("JWT_EXPIRATION")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    def _build_db_uri(self, prefix: str) -> str:
        db_url = os.getenv(f"{prefix}_DATABASE_URL")
        if not db_url:
            db_url = os.getenv("DATABASE_URL")
        if db_url:
            print("PostgreSQL                       = True")
            print("SQLite                           = False")
            return db_url
        else:
            print("PostgreSQL                       = False")

        # Falback to SQLite if PostgreSQL is not configured
        db_name = os.environ.get(f"{prefix}_MEDIA_DATABASE")
        if not db_name:
            db_name = os.environ.get("MEDIA_DATABASE")

        if db_name:
            print("SQLite                           = True")
            data_base_path = Path(__file__).resolve().parents[2]
            return f"sqlite:///{data_base_path / db_name}"
        else:
            print("SQLite                           = False")

        raise RuntimeError("DATABASE_URL (PostgreSQL) or MEDIA_DATABASE (SQLite) environment variable is required")

    def _get_media_path(self, prefix: str) -> str:
        path = os.environ.get(f"{prefix}_MEDIA_BASE_PATH")
        if not path:
            path = os.environ.get("MEDIA_BASE_PATH")
            if path:
                return path
        else:
            return path

        raise RuntimeError("MEDIA_BASE_PATH environment variable is required")

    def _get_debug_mode(self, prefix: str) -> str:
        debug = os.environ.get(f"{prefix}_DEBUG")
        if debug is None:
            debug = os.environ.get("DEBUG")
            if debug is None:
                debug = "False"
        return debug == "True"

class DevelopmentConfig(Config):
    def __init__(self):
        self.DEBUG = self._get_debug_mode("DEV")
        self.SQLALCHEMY_DATABASE_URI = self._build_db_uri("DEV")
        self.MEDIA_BASE_PATH = self._get_media_path("DEV")


class TestingConfig(Config):
    def __init__(self):
        self.DEBUG = self._get_debug_mode("TST")
        self.SQLALCHEMY_DATABASE_URI = self._build_db_uri("TST")
        self.MEDIA_BASE_PATH = self._get_media_path("TST")


class ProductionConfig(Config):
    def __init__(self):
        self.DEBUG = self._get_debug_mode("PRD")
        self.SQLALCHEMY_DATABASE_URI = self._build_db_uri("PRD")
        self.MEDIA_BASE_PATH = self._get_media_path("PRD")


def get_config(env_name: str | None = None) -> Config:
    env = (env_name or os.environ.get("FLASK_ENV", "development")).lower()

    config_map = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }

    config_class = config_map.get(env)
    if not config_class:
        raise ValueError(f"Unknown environment: '{env}'. Expected development, testing, or production.")

    # Only the selected class is instantiated and validated here
    return config_class()
