#!/bin/bash

set -e

echo "Waiting for PostgreSQL..."
until nc -z $POSTGRES_HOST $POSTGRES_PORT; do
  sleep 1
  echo "Waiting for PostgreSQL..."
done
echo "PostgreSQL is ready!"

echo "Waiting for Redis..."
until nc -z $REDIS_HOST $REDIS_PORT; do
  sleep 1
  echo "Waiting for Redis..."
done
echo "Redis is ready!"

echo "Running database migrations..."
cd /app
python -m alembic upgrade head || echo "Upgrade failed, continuing..."

echo "Seeding database..."
python scripts/seed_db.py || echo "Seed failed, continuing..."

echo "Starting application..."
exec python -m uvicorn src.ebcom.main:app --host 0.0.0.0 --port 8000 --reload