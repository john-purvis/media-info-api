# media_info_api/__init__.py
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from flasgger import Swagger
from flask import Flask, jsonify
from sqlalchemy import text
from werkzeug.security import generate_password_hash

from media_info_api.common.config import get_config
from media_info_api.common.utils import os_current_path, os_list_files
from media_info_api.media.models.catalog import Catalog
from media_info_api.media.models.media import Media
from media_info_api.media.models.user import User
from media_info_api.media.routes.admin import admin_bp
from media_info_api.media.routes.catalog import catalog_bp
from media_info_api.media.routes.media import media_bp
from media_info_api.media.routes.root import root_bp
from media_info_api.media.routes.user import auth_bp, users_bp


def create_app(config_name=None):
    # APP_ENV should be already set if running in 'production'
    # or be set by run.py in development or testing.
    env = os.environ.get("APP_ENV")
    if env is None and config_name is None:
        #  fail fast if both APP_ENV and config_name are not set, to avoid accidentally running in the wrong environment
        raise RuntimeError("APP_ENV environment variable is not set")
    elif config_name is None:
        # this path used in production to get config_name from APP_ENV
        config_name = env.lower()
        if config_name not in ["development", "testing", "production"]:
            raise RuntimeError(f"Invalid APP_ENV value: {config_name}")
    elif config_name is not None:
        # this path is for the CLI interface, where config_name is passed in as an argument
        if config_name.lower() not in ["development", "testing", "production"]:
            raise RuntimeError(f"Invalid config_name value: {config_name}")
        # if config_name is provided, set APP_ENV to match it
        os.environ["APP_ENV"] = config_name.lower()

    # only overwrite existing variables when not in production
    if env != "production":
        load_dotenv(override=True)
    else:
        load_dotenv(override=False)

    media_app = Flask(__name__)
    print(f"Flask started with config        = {config_name}")

    media_app.config.from_object(get_config(config_name))

    DEBUG                      = media_app.config["DEBUG"]
    JSON_SORT_KEYS             = media_app.config["JSON_SORT_KEYS"]
    SECRET_KEY                 = media_app.config["SECRET_KEY"]
    JWT_ALGORITHM              = media_app.config["JWT_ALGORITHM"]
    JWT_SECRET_KEY             = media_app.config["JWT_SECRET_KEY"]
    JWT_EXPIRATION             = media_app.config["JWT_EXPIRATION"]
    SQLALCHEMY_DATABASE_URI    = media_app.config["SQLALCHEMY_DATABASE_URI"]
    MEDIA_BASE_PATH            = media_app.config["MEDIA_BASE_PATH"]
    media_app.json.sort_keys   = JSON_SORT_KEYS


    print(f"Environment configured           = {config_name}")
    print(f"    SQLALCHEMY_DATABASE_URI      = {SQLALCHEMY_DATABASE_URI}")
    print(f"    MEDIA_BASE_PATH              = {MEDIA_BASE_PATH}")
    print(f"    JSON_SORT_KEYS               = {JSON_SORT_KEYS}")
    print(f"    DEBUG                        = {DEBUG}")
    if DEBUG:
        print(f"    SECRET_KEY                   = {SECRET_KEY}")
        print(f"    JWT_ALGORITHM                = {JWT_ALGORITHM}")
        print(f"    JWT_SECRET_KEY               = {JWT_SECRET_KEY}")
        print(f"    JWT_EXPIRATION               = {JWT_EXPIRATION}")

    if DEBUG and Path("/app").exists():
        # Running inside Docker container
        print("Current working directory:")
        os_current_path()
        print("Listing /app and subdirectories:")
        os_list_files(Path("/app"))
        print("Listing /app/media_info_api and subdirectories:")
        os_list_files(Path("/app") / "media_info_api")
        print("Listing /app/media_info_api/media and subdirectories:")
        os_list_files(Path("/app") / "media_info_api" / "media")

    @media_app.errorhandler(400)
    def bad_request(error):
        return jsonify({"error": error.description}), 400
    @media_app.errorhandler(401)
    def unauthorized(error):
        return jsonify({"error": "Authentication required"}), 401
    @media_app.errorhandler(403)
    def forbidden(error):
        return jsonify({"error": "Access denied"}), 403
    @media_app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Resource not found"}), 404
    @media_app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"error": error.description}), 405
    @media_app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({"error": "An unexpected error occurred"}), 500
    if DEBUG:
        print("Custom error handlers registered")

    from media_info_api.common.extensions import media_db, migrate
    media_db.init_app(media_app)
    if DEBUG:
        print("SQLAchemy initialized")

    with media_app.app_context():
        if media_db.engine.url.drivername == 'sqlite':
            # enable batch mode for sqlite to help solve
            # SQlite's ALTER TABLE and constraint limitations
            migrate.init_app(media_app, media_db, render_as_batch=True)
        else:
            migrate.init_app(media_app, media_db)
    if DEBUG:
        print("Migrations enabled")

    media_app.register_blueprint(auth_bp)
    media_app.register_blueprint(root_bp)
    media_app.register_blueprint(admin_bp, url_prefix="/admin")
    media_app.register_blueprint(catalog_bp, url_prefix="/catalog")
    media_app.register_blueprint(media_bp, url_prefix="/media")
    media_app.register_blueprint(users_bp, url_prefix="/users")
    if DEBUG:
        print("Blueprints registered")

    # The securityDefinition below is used by Swagger to describe the
    # authentication mechanism for the API.
    # It creates the Authorize button and input box in the Swagger interface,
    # allowing users to input their JWT token for authenticated requests.
    swagger_data = {
        "swagger": "2.0",
        "info": {
            "title": "Recipe Book API",
            "version": "1.0.0"
        },
        "securityDefinitions": {
            "AuthKey": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": "Enter your JWT token with the 'Bearer' prefix. Example: 'Bearer eyJhbGciOi...'",
                "example": "Bearer "
            }
        }
    }
    swagger = Swagger(media_app, template=swagger_data)  # noqa: F841
    if DEBUG:
        print("Swagger docs registered")

    print("Flask app created successfully")

    @media_app.teardown_appcontext
    def close_db(exception: Exception):
        from flask import g
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @media_app.shell_context_processor
    def make_shell_context():
        return {"db": media_db, "Media": Media, "User": User, "Catalog": Catalog}

    import click
    from flask.cli import with_appcontext
    # flask --app media_info_api hash-password <password>
    @media_app.cli.command("hash-password")
    @click.argument("password")
    @with_appcontext
    def hash_password_command(password):
        print(generate_password_hash(password))

    def _parse_dt(dt_str):
        return datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S") if dt_str else None

    import click
    from flask.cli import with_appcontext
    # flask --app media_info_api seed-db
    @media_app.cli.command("seed-db")
    @click.option("--reset", is_flag=True, help="Clear existing users, media, and catalog data before seeding.")
    @with_appcontext
    def seed_db_command(reset):
        """Seed the database with initial users, media, and catalog records."""
        if reset:
            click.echo("Clearing existing data...")
            media_db.session.query(Catalog).delete()
            media_db.session.query(Media).delete()
            media_db.session.query(User).delete()
            media_db.session.commit()
        elif media_db.session.query(User).first():
            click.echo("Database already seeded. Run 'flask seed-db --reset' to overwrite.")
            return

        # 1. Seed Users
        users_data = [
            {
                "id": 1,
                "username": "admin",
                "password_hash": "scrypt:32768:8:1$5R7INDNQbky3BuU4$412d8580f60609b886942f9891f7bbba8f17271a9fffd72d7d75bed5e52dddd650cdf3f2e6a592e7a63a2c966ad382908bb7222c0855eb58722cc447d438006a",
                "is_admin": True,
                "email": "admin@media_info.com",
                "phone": "5555555555",
                "date_created": _parse_dt("2026-11-17 06:14:02"),
                "role": "admin",
            },
            {
                "id": 2,
                "username": "erica",
                "password_hash": "scrypt:32768:8:1$ZM6uOe9B6k14nGNN$b678a395cca1c960d8090719d2795d11b28a5de691dede7c24095b5daaca0c12fa2e3d79c1ba3f7979feded66c6d8e1c5fd4259fc613687c3e0c476085339aa6",
                "is_admin": False,
                "email": "erican@media-info.com",
                "phone": "5554444444",
                "date_created": _parse_dt("2026-11-17 06:14:02"),
                "role": "user",
            },
            {
                "id": 3,
                "username": "jerry",
                "password_hash": "scrypt:32768:8:1$ZM6uOe9B6k14nGNN$b678a395cca1c960d8090719d2795d11b28a5de691dede7c24095b5daaca0c12fa2e3d79c1ba3f7979feded66c6d8e1c5fd4259fc613687c3e0c476085339aa6",
                "is_admin": False,
                "email": "awesome_jerry@media-info.com",
                "phone": "2325688989",
                "date_created": _parse_dt("2026-11-17 06:14:02"),
                "role": "user",
            },
        ]
        media_db.session.add_all([User(**u) for u in users_data])
        media_db.session.flush()

        # 2. Seed Media
        media_data = [
            {"id": 1, "type": "movie", "title": "The Matrix", "year": 1999, "duration": 8160, "certificate": "R", "genres": "Action, Sci-Fi", "description": "A computer hacker discovers that his life is nothing more than an elaborate simulation run by an evil AI.", "imdb_id": "tt0133093", "tmdb_id": "603-the-matrix", "user_id": 1, "wiki_id": "The_Matrix"},
            {"id": 2, "type": "movie", "title": "Liger", "year": 2021, "duration": 8400, "certificate": "PG-13", "genres": "Action, Drama, Romance", "description": "A story about martial arts, dreams and star crossed lovers. Liger is an MMA fighter who trains hard and rises up the ranks with one goal in mind, to fight like his idol, world renowned MMA fighter Mark Anderson and get noticed by him.", "imdb_id": "tt4435072", "tmdb_id": "787163", "user_id": 2, "wiki_id": "Liger"},
            {"id": 3, "type": "movie", "title": "Inception", "year": 2010, "duration": 8880, "certificate": "PG-13", "genres": "Action, Adventure, Sci-Fi", "description": "A thief who steals corporate secrets through the use of dream-sharing technology is given the inverse task of planting an idea into the mind of a C.E.O.", "imdb_id": "tt1375666", "tmdb_id": "27205-inception", "user_id": 1, "wiki_id": "Inception"},
            {"id": 4, "type": "movie", "title": "The Dark Knight", "year": 2008, "duration": 9120, "certificate": "PG-13", "genres": "Action, Crime, Drama", "description": "When the menace known as the Joker wreaks havoc and chaos on the people of Gotham, Batman must accept one of the greatest psychological and physical tests of his ability to fight injustice.", "imdb_id": "tt0468569", "tmdb_id": "155-the-dark-knight", "user_id": 1, "wiki_id": "The_Dark_Knight"},
            {"id": 5, "type": "movie", "title": "Interstellar", "year": 2014, "duration": 10140, "certificate": "PG-13", "genres": "Adventure, Drama, Sci-Fi", "description": "A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.", "imdb_id": "tt0816692", "tmdb_id": "157336-interstellar", "user_id": 2, "wiki_id": "Interstellar_(film)"},
            {"id": 6, "type": "movie", "title": "Pulp Fiction", "year": 1994, "duration": 9240, "certificate": "R", "genres": "Crime, Drama", "description": "The lives of two mob hitmen, a boxer, a gangster and his wife, and a pair of diner bandits intertwine in four tales of violence and redemption.", "imdb_id": "tt0110912", "tmdb_id": "680-pulp-fiction", "user_id": 1, "wiki_id": "Pulp_Fiction"},
            {"id": 7, "type": "movie", "title": "The Shawshank Redemption", "year": 1994, "duration": 8520, "certificate": "R", "genres": "Drama", "description": "Over the course of several years, two convicts form a friendship, seeking consolation and, eventually, redemption through basic compassion.", "imdb_id": "tt0111161", "tmdb_id": "278-the-shawshank-redemption", "user_id": 2, "wiki_id": "The_Shawshank_Redemption"},
            {"id": 8, "type": "movie", "title": "Fight Club", "year": 1999, "duration": 8340, "certificate": "R", "genres": "Drama", "description": "An insomniac office worker and a devil-may-care soap maker form an underground fight club that evolves into much more.", "imdb_id": "tt0137523", "tmdb_id": "550-fight-club", "user_id": 1, "wiki_id": "Fight_Club"},
            {"id": 9, "type": "movie", "title": "Forrest Gump", "year": 1994, "duration": 8520, "certificate": "PG-13", "genres": "Drama, Romance", "description": "The history of the United States from the 1950s to the '70s unfolds from the perspective of an Alabama man with an IQ of 75, who yearns to be reunited with his childhood sweetheart.", "imdb_id": "tt0109830", "tmdb_id": "13-forrest-gump", "user_id": 3, "wiki_id": "Forrest_Gump"},
            {"id": 10, "type": "movie", "title": "The Godfather", "year": 1972, "duration": 10500, "certificate": "R", "genres": "Crime, Drama", "description": "The aging patriarch of an organized crime dynasty in postwar New York City transfers control of his clandestine empire to his reluctant youngest son.", "imdb_id": "tt0068646", "tmdb_id": "238-the-godfather", "user_id": 1, "wiki_id": "The_Godfather"},
        ]
        media_db.session.add_all([Media(**m) for m in media_data])
        media_db.session.flush()

        # 3. Seed Catalog
        catalog_data = [
            {"id": 1, "date_created": _parse_dt("2026-11-13 15:27:46"), "date_archived": _parse_dt("2026-11-19 11:40:22"), "location": "local", "label": "", "file_media": "The Matrix (1999) [1080P.BRRIP.X264].mp4", "file_media_nfo": "The Matrix (1999).nfo", "file_media_img": "The Matrix (1999).jpg", "path_media_rel": "/movies/[M-N]/Matrix, The (1999)", "path_media_sub": "/movies/[M-N]/Matrix, The (1999)/subs", "path_media_img": "/movies/[M-N]/Matrix, The (1999)/screens", "media_id": 1, "user_id": 1},
            {"id": 2, "date_created": _parse_dt("2026-11-13 15:27:46"), "date_archived": _parse_dt("2024-10-19 11:40:22"), "location": "archive", "label": "20261105-archive-disk-liger", "file_media": "Liger (2021) [XVID.HQ.AC3].avi", "file_media_nfo": "Liger (2021).nfo", "file_media_img": "Liger (2021).jpg", "path_media_rel": "/movies/[K-L]/Liger (2021)", "path_media_sub": "/movies/[K-L]/Liger (2021)/subs", "path_media_img": "/movies/[K-L]/Liger (2021)/screens", "media_id": 2, "user_id": 2},
            {"id": 3, "date_created": _parse_dt("2026-11-13 15:28:10"), "date_archived": _parse_dt("2026-11-19 11:40:22"), "location": "local", "label": "", "file_media": "Inception (2010) [1080P.BLURAY.X264].mkv", "file_media_nfo": "Inception (2010).nfo", "file_media_img": "Inception (2010).jpg", "path_media_rel": "/movies/[I-J]/Inception (2010)", "path_media_sub": "/movies/[I-J]/Inception (2010)/subs", "path_media_img": "/movies/[I-J]/Inception (2010)/screens", "media_id": 3, "user_id": 1},
            {"id": 4, "date_created": _parse_dt("2026-11-13 15:29:05"), "date_archived": _parse_dt("2024-11-19 11:40:22"), "location": "local", "label": "", "file_media": "The Dark Knight (2008) [2160P.UHD.X265].mkv", "file_media_nfo": "The Dark Knight (2008).nfo", "file_media_img": "The Dark Knight (2008).jpg", "path_media_rel": "/movies/[C-D]/Dark Knight, The (2008)", "path_media_sub": "/movies/[C-D]/Dark Knight, The (2008)/subs", "path_media_img": "/movies/[C-D]/Dark Knight, The (2008)/screens", "media_id": 4, "user_id": 1},
            {"id": 5, "date_created": _parse_dt("2026-11-13 15:30:12"), "date_archived": _parse_dt("2026-10-18 09:15:00"), "location": "archive", "label": "20261118-archive-disk-scifi-01", "file_media": "Interstellar (2014) [1080P.BRRIP.X264].mp4", "file_media_nfo": "Interstellar (2014).nfo", "file_media_img": "Interstellar (2014).jpg", "path_media_rel": "/movies/[I-J]/Interstellar (2014)", "path_media_sub": "/movies/[I-J]/Interstellar (2014)/subs", "path_media_img": "/movies/[I-J]/Interstellar (2014)/screens", "media_id": 5, "user_id": 2},
            {"id": 6, "date_created": _parse_dt("2026-11-13 15:31:44"), "date_archived": _parse_dt("2025-11-19 11:40:22"), "location": "local", "label": "", "file_media": "Pulp Fiction (1994) [1080P.BLURAY.X264].mp4", "file_media_nfo": "Pulp Fiction (1994).nfo", "file_media_img": "Pulp Fiction (1994).jpg", "path_media_rel": "/movies/[O-P]/Pulp Fiction (1994)", "path_media_sub": "/movies/[O-P]/Pulp Fiction (1994)/subs", "path_media_img": "/movies/[O-P]/Pulp Fiction (1994)/screens", "media_id": 6, "user_id": 1},
            {"id": 7, "date_created": _parse_dt("2026-11-13 15:32:19"), "date_archived": _parse_dt("2026-10-19 11:40:22"), "location": "archive", "label": "20261119-archive-disk-drama-01", "file_media": "The Shawshank Redemption (1994) [1080P.BRRIP.X264].mkv", "file_media_nfo": "The Shawshank Redemption (1994).nfo", "file_media_img": "The Shawshank Redemption (1994).jpg", "path_media_rel": "/movies/[S-T]/Shawshank Redemption, The (1994)", "path_media_sub": "/movies/[S-T]/Shawshank Redemption, The (1994)/subs", "path_media_img": "/movies/[S-T]/Shawshank Redemption, The (1994)/screens", "media_id": 7, "user_id": 2},
            {"id": 8, "date_created": _parse_dt("2026-11-13 15:33:50"), "date_archived": _parse_dt("2025-11-19 11:40:22"), "location": "local", "label": "", "file_media": "Fight Club (1999) [1080P.BRRIP.X264].mp4", "file_media_nfo": "Fight Club (1999).nfo", "file_media_img": "Fight Club (1999).jpg", "path_media_rel": "/movies/[E-F]/Fight Club (1999)", "path_media_sub": "/movies/[E-F]/Fight Club (1999)/subs", "path_media_img": "/movies/[E-F]/Fight Club (1999)/screens", "media_id": 8, "user_id": 1},
            {"id": 9, "date_created": _parse_dt("2026-11-13 15:34:11"), "date_archived": _parse_dt("2026-11-19 11:40:22"), "location": "local", "label": "", "file_media": "Forrest Gump (1994) [1080P.WEBRIP.X264].mp4", "file_media_nfo": "Forrest Gump (1994).nfo", "file_media_img": "Forrest Gump (1994).jpg", "path_media_rel": "/movies/[E-F]/Forrest Gump (1994)", "path_media_sub": "/movies/[E-F]/Forrest Gump (1994)/subs", "path_media_img": "/movies/[E-F]/Forrest Gump (1994)/screens", "media_id": 9, "user_id": 3},
            {"id": 10, "date_created": _parse_dt("2026-11-13 15:35:02"), "date_archived": _parse_dt("2026-10-20 14:05:10"), "location": "archive", "label": "20261120-archive-disk-classics-01", "file_media": "The Godfather (1972) [1080P.BLURAY.X265].mkv", "file_media_nfo": "The Godfather (1972).nfo", "file_media_img": "The Godfather (1972).jpg", "path_media_rel": "/movies/[G-H]/Godfather, The (1972)", "path_media_sub": "/movies/[G-H]/Godfather, The (1972)/subs", "path_media_img": "/movies/[G-H]/Godfather, The (1972)/screens", "media_id": 10, "user_id": 1},
            ]
        media_db.session.add_all([Catalog(**c) for c in catalog_data])
        media_db.session.commit()

        # 4. Sync PostgreSQL sequences so future auto-increment inserts don't collide
        if "postgres" in media_db.engine.dialect.name:
            for table in ("users", "media", "catalog"):
                media_db.session.execute(
                    text(
                        f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                        f"COALESCE((SELECT MAX(id) FROM {table}), 0) + 1, false)"
                    )
                )
            media_db.session.commit()
        click.echo("Database seeded successfully!")


    import click
    from flask.cli import with_appcontext


    # flask --app media_info_api promote-user <username>
    @media_app.cli.command("promote-user")
    @click.argument("username")
    @with_appcontext
    def promote_user_command(username):
        """Promote a user to admin by username."""
        user = User.query.filter_by(username=username).first()
        if not user:
            click.echo(f"User '{username}' not found.")
            return

        user.is_admin = 1         # or True, depending how you store it
        user.role = "admin"       # keep role in sync
        media_db.session.commit()

        click.echo(f"User '{username}' promoted to admin.")

    import click
    from flask.cli import with_appcontext


    # flask --app media_info_api demote-user <username>
    @media_app.cli.command("demote-user")
    @click.argument("username")
    @with_appcontext
    def demote_user_command(username):
        """Demote a user from admin by username."""
        user = User.query.filter_by(username=username).first()
        if not user:
            click.echo(f"User '{username}' not found.")
            return

        user.is_admin = 0         # or False, depending how you store it
        user.role = "user"       # keep role in sync
        media_db.session.commit()

        click.echo(f"User '{username}' demoted to user.")

    return media_app
