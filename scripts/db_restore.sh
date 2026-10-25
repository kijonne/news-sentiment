#!/bin/bash
set -euo pipefail

# Restore PostgreSQL database from a backup file
# Usage: ./scripts/db_restore.sh backup_file.sql

if [ $# -lt 1 ]; then
  echo "Usage: $0 backup_file.sql"
  exit 1
fi

BACKUP_FILE="$1"
CONTAINER="news-sentiment-postgres"
DB_USER="postgres"
DB_NAME="news_sentiment"

if [ ! -f "${BACKUP_FILE}" ]; then
  echo "Backup file not found: ${BACKUP_FILE}"
  exit 1
fi

if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER}$"; then
  echo "Container ${CONTAINER} is not running. Start it first: docker compose up -d postgres"
  exit 1
fi

echo "Restoring database ${DB_NAME} from ${BACKUP_FILE}..."
cat "${BACKUP_FILE}" | docker exec -i "${CONTAINER}" psql -U "${DB_USER}" -d "${DB_NAME}"

echo "Restore complete."
