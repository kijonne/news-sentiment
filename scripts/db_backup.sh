#!/bin/bash
set -euo pipefail

# Backup PostgreSQL database used by news-sentiment
# Usage: ./scripts/db_backup.sh [backup_file.sql]

BACKUP_FILE="${1:-db_backup_$(date +%Y%m%d_%H%M%S).sql}"
CONTAINER="news-sentiment-postgres"
DB_USER="postgres"
DB_NAME="news_sentiment"

if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER}$"; then
  echo "Container ${CONTAINER} is not running. Start it first: docker compose up -d postgres"
  exit 1
fi

echo "Backing up database ${DB_NAME} to ${BACKUP_FILE}..."
docker exec -t "${CONTAINER}" pg_dump -U "${DB_USER}" -d "${DB_NAME}" > "${BACKUP_FILE}"

echo "Backup saved to: ${BACKUP_FILE}"
