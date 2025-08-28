#!/bin/bash
set -euo pipefail

# Configuration
WORKDIR="/Users/amandawithrow/Documents/KaleidoscopeAI_LLC/Teal Health/Hubspot ETL"
PYTHON="$WORKDIR/myenv/bin/python"
SERVICE_ACCOUNT_JSON="$WORKDIR/service_account.json"   # <- put your actual file name here
SPREADSHEET_ID="1GEbOn5RElD47fxVIe-e5623bHsuLf2quNfUPaxKuZ78"                         # <- paste your Google Sheet ID
HUBSPOT_TOKEN="YOUR_HUBSPOT_ACCESS_TOKEN_HERE"                     # <- paste your HubSpot token

# Log file for this run
LOG_FILE="$WORKDIR/hubspot_cron_$(date +%Y%m%d_%H%M%S).log"

# Change to working directory
cd "$WORKDIR"

# Log start
echo "$(date): 🚀 Starting HubSpot ETL run" | tee -a "$LOG_FILE"

# Run the loader with append mode and incremental sync
"$PYTHON" hubspot_loader.py \
  --token "$HUBSPOT_TOKEN" \
  --property user_status \
  --rate-limit 12 \
  --max-workers 2 \
  --start-date "2025-07-01T00:00:00.000Z" \
  --spreadsheet-id "$SPREADSHEET_ID" \
  --service-account "$SERVICE_ACCOUNT_JSON" \
  --mode append \
  --incremental \
  --output "hubspot_user_status_backlog_$(date +%Y%m%d_%H%M%S).csv" \
  2>&1 | tee -a "$LOG_FILE"

# Check exit status
if [ $? -eq 0 ]; then
    echo "$(date): ✅ HubSpot ETL completed successfully" | tee -a "$LOG_FILE"
else
    echo "$(date): ❌ HubSpot ETL failed" | tee -a "$LOG_FILE"
    exit 1
fi

# Clean up old log files (keep last 7 days)
find "$WORKDIR" -name "hubspot_cron_*.log" -mtime +7 -delete

# Clean up old CSV files (keep last 7 days)
find "$WORKDIR" -name "hubspot_user_status_backlog_*.csv" -mtime +7 -delete

echo "$(date): 🧹 Cleanup completed" | tee -a "$LOG_FILE" 