#!/bin/bash
# backup.sh — Daily project backup script

DATE=$(date +%Y%m%d)
SOURCE_DIR="./data"
DEST_DIR="./backups"
LOG_FILE="./logs/backup_${DATE}.log"

mkdir -p "$DEST_DIR" "./logs"

echo "[$(date)] Starting backup pipeline..." >> "$LOG_FILE"

tar -czf "${DEST_DIR}/backup_${DATE}.tar.gz" "$SOURCE_DIR" 2>> "$LOG_FILE"

if [ $? -eq 0 ]; then
    echo "[$(date)] Backup completed successfully." >> "$LOG_FILE"
else
    echo "[$(date)] ERROR: Backup pipeline failed!" >> "$LOG_FILE"
    exit 1
fi
