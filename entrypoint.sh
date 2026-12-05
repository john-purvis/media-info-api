#!/bin/sh
set -e

# set the application run mode (development, testing, production)
export APP_ENV=development

# set the Flask application entry point
export FLASK_APP=media_info_api:create_app

echo "Running database migrations..."
flask --app "media_info_api:create_app()" db upgrade

echo "Seeding database..."
flask --app "media_info_api:create_app()" seed-db

echo "Starting server on port ${PORT:-5000}..."
exec gunicorn --bind "0.0.0.0:${PORT:-5000}" "media_info_api:create_app()"