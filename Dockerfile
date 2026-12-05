# Use an official lightweight Python runtime
FROM python:3.14.8

# Prevent Python from writing .pyc files
# ENV PYTHONDONTWRITEBYTECODE=1

# Prevent Python from buffering stdout and stderr
ENV PYTHONUNBUFFERED=1

# set the application run mode (development, testing, production)
ENV APP_ENV=production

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

# Fix Windows line endings and make entrypoint script executable
RUN sed -i 's/\r$//' /app/entrypoint.sh && chmod +x /app/entrypoint.sh

# Expose the port Gunicorn will run on
EXPOSE 5000

# Run the application using Gunicorn
# CMD flask db upgrade && gunicorn --bind 0.0.0.0:${PORT:-5000} "media_info_api:create_app()"

# use entrypoint script to set up environment variables and run the application
ENTRYPOINT ["/app/entrypoint.sh"]