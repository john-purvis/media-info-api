# Use an official lightweight Python runtime
FROM python:3.14.8

# Prevent Python from writing .pyc files
# ENV PYTHONDONTWRITEBYTECODE=1

# Prevent Python from buffering stdout and stderr
ENV PYTHONUNBUFFERED=1

# set the application run mode (development, testing, production)
ENV APP_ENV=development

# set the Flask application entry point
ENV FLASK_APP=media_info_api:create_app

# Set the working directory inside the container
WORKDIR /app

# Copy and install dependencies first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Expose the port Gunicorn will run on
EXPOSE 5000

# Run the application using Gunicorn
# Local development command (uncomment for local development)
# CMD ["gunicorn", "--bind", "0.0.0.0:5000", "media_info_api:create_app()"]
# Render deployment command (uncomment for Render deployment)
CMD flask db upgrade && gunicorn --bind 0.0.0.0:${PORT:-5000} "media_info_api:create_app()"