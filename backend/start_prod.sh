#!/bin/bash

# Exit on error
set -e

echo "Starting EchoShield Backend in Production Mode..."

# Run migrations if using alembic (commented out as create_tables is in main.py)
# alembic upgrade head

# Start Gunicorn with Uvicorn workers
# Note: Multiple workers require Redis for WebSocket synchronization.
# Default to 1 worker to ensure WebSockets work out of the box.
WORKERS=${WEB_CONCURRENCY:-1}

exec gunicorn backend.app.main:app \
    --workers $WORKERS \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --access-log-file - \
    --error-log-file - \
    --timeout 120
