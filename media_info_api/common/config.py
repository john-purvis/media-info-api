import os
from pathlib import Path


def _normalize_postgres_url(url: str | None) -> str | None:
    if not url:
        return None
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url

class Config:
    JSON_SORT_KEYS = os.environ.get("JSON_SORT_KEYS") == "True"
    SECRET_KEY = os.environ.get("SECRET_KEY")
    JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
    JWT_EXPIRATION = os.environ.get("JWT_EXPIRATION")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    def _build_db_uri(self, prefix: str) -> str:
        # look for a database URL with the given prefix (e.g., DEV, TST, PRD)
        db_url = os.getenv(f"{prefix}_DATABASE_URL")
        if not db_url:
            # look for a database URL without a prefix (e.g., DATABASE_URL)
            db_url = os.getenv("DATABASE_URL")

        # what kind of database are we using?
        if db_url and "postgres" in db_url:
            # like postgresql+psycopg://admin:g0dM0d3@postgres:5432/media_info_db
            # or postgresql://admin:PhJqWKe5CSgsfuegXFYTrePugRos1GUJ@dpg-dc8ppiifngtc73c8cs70-a/render_postgres_db_drxu
            # do we need to call _normalize_postgres_url?
            print("PostgreSQL                       = True")
            print("SQLite                           = False")
            return db_url
        if db_url and "sqlite" in db_url:
            # like sqlite:///d/media-info-api/media_info_api.db
            print("PostgreSQL                       = False")
            print("SQLite                           = True")
            return db_url
        elif db_url:
            # like media_info.db
            print("PostgreSQL                       = False")
            print("SQLite                           = True")
            data_base_path = Path(__file__).resolve().parents[2]
            db_url = f"sqlite:///{data_base_path / db_url}"
            return db_url

        raise RuntimeError("DATABASE_URL (PostgreSQL) environment variable is required")

    def _get_media_path(self, prefix: str) -> str:
        # get the physical media storage path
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
    env = (env_name or os.environ.get("APP_ENV", "development")).lower()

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
