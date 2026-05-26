#!/bin/bash
set -e

echo "Pulling latest code..."
git pull

echo "Building and restarting containers..."
docker-compose down --remove-orphans
sleep 10
docker-compose up --build -d

echo "Running migrations..."
docker-compose exec -T web python manage.py migrate --noinput

echo "Collecting static files..."
docker-compose exec -T web python manage.py collectstatic --noinput

echo "Done. Server is up to date."