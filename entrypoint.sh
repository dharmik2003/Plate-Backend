#!/bin/sh
set -e

echo "Applying migrations..."
python manage.py migrate --noinput

echo "Seeding meals (idempotent)..."
python manage.py seed_meals

echo "Starting server..."
exec python manage.py runserver 0.0.0.0:8000
