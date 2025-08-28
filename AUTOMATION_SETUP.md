# HubSpot ETL Automation Setup Guide

## Overview
This guide shows you how to set up automatic HubSpot ETL runs every 2 hours with **append mode** (only adds new/changed records) and **incremental sync** (only fetches data since last run).

## Features Added

### 🔄 Append Mode
- **Overwrite mode**: Replaces entire spreadsheet (default)
- **Append mode**: Only adds new/changed records
- **Deduplication**: Prevents duplicate entries
- **Smart sync**: Uses `sync_date` to track changes

### ⚡ Incremental Sync
- **Automatic**: Detects last sync from Google Sheets
- **Efficient**: Only fetches data since last run
- **Fallback**: Full sync if no previous data found

## Setup Steps

### 1. Google Sheets API Setup

#### Create Service Account
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Google Sheets API
4. Go to **IAM & Admin** → **Service Accounts**
5. Create new service account
6. Download JSON key file
7. Place in your project directory as `service_account.json`

#### Share Spreadsheet
1. Open your target Google Sheet
2. Click **Share** button
3. Add service account email (from JSON file) as **Editor**
4. Copy the spreadsheet ID from the URL

### 2. HubSpot API Setup

#### Create Private App
1. Go to **Settings** → **Account Setup** → **Integrations** → **Private Apps**
2. Create new private app
3. Grant **Contacts** read access
4. Copy the access token

### 3. Configuration

#### Update `run_loader.sh`
```bash
# Edit these values in run_loader.sh:
SERVICE_ACCOUNT_JSON="$WORKDIR/service_account.json"  # Your JSON file name
SPREADSHEET_ID="1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms"  # Your sheet ID
HUBSPOT_TOKEN="pat-na1-..."  # Your HubSpot token
```

#### Make Script Executable
```bash
chmod +x run_loader.sh
```

### 4. Test Run

#### Manual Test
```bash
./run_loader.sh
```

#### Check Logs
```bash
tail -f hubspot_cron_*.log
```

## Deployment Options

### Option A: Local Cron Job (Mac)

#### Add Cron Entry
```bash
crontab -e
```

Add this line (runs every 2 hours at :00):
```bash
0 */2 * * * /bin/bash "/Users/amandawithrow/Documents/KaleidoscopeAI_LLC/Teal Health/Hubspot ETL/run_loader.sh"
```

#### Verify Cron
```bash
crontab -l
```

### Option B: GitHub Actions (Cloud)

#### Push to GitHub
```bash
git add .
git commit -m "Add automated ETL with append mode"
git push origin main
```

#### Set Repository Secrets
1. Go to your repo → **Settings** → **Secrets and variables** → **Actions**
2. Add these secrets:
   - `HUBSPOT_TOKEN`: Your HubSpot access token
   - `GOOGLE_SERVICE_ACCOUNT_JSON`: Contents of your service account JSON file
   - `SPREADSHEET_ID`: Your Google Sheet ID

#### Manual Trigger
- Go to **Actions** tab
- Click **HubSpot ETL every 2 hours**
- Click **Run workflow**

## Usage Examples

### Command Line Options

#### Append Mode (Recommended for automation)
```bash
python hubspot_loader.py \
  --token "your_token" \
  --spreadsheet-id "sheet_id" \
  --service-account "service_account.json" \
  --mode append \
  --incremental
```

#### Overwrite Mode (Full sync)
```bash
python hubspot_loader.py \
  --token "your_token" \
  --spreadsheet-id "sheet_id" \
  --service-account "service_account.json" \
  --mode overwrite
```

#### Custom Rate Limiting
```bash
python hubspot_loader.py \
  --token "your_token" \
  --rate-limit 10 \
  --max-workers 1 \
  --mode append \
  --incremental
```

### Automation Scripts

#### Every 2 Hours (Cron)
```bash
0 */2 * * * /path/to/run_loader.sh
```

#### Every Hour (Cron)
```bash
0 * * * * /path/to/run_loader.sh
```

#### Daily at 2 AM (Cron)
```bash
0 2 * * * /path/to/run_loader.sh
```

## Monitoring & Troubleshooting

### Log Files
- **Cron logs**: `hubspot_cron_YYYYMMDD_HHMMSS.log`
- **Application logs**: `hubspot_loader.log`
- **CSV outputs**: `hubspot_user_status_backlog_YYYYMMDD_HHMMSS.csv`

### Check Status
```bash
# View recent logs
ls -la hubspot_cron_*.log | tail -5

# Check last run
tail -20 hubspot_cron_*.log | grep -E "(Starting|completed|failed)"

# Monitor in real-time
tail -f hubspot_cron_*.log
```

### Common Issues

#### Rate Limiting
- Reduce `--rate-limit` value
- Reduce `--max-workers` to 1
- Check HubSpot API limits

#### Google Sheets Errors
- Verify service account has Editor access
- Check spreadsheet ID is correct
- Ensure JSON key file is valid

#### HubSpot Errors
- Verify access token is valid
- Check property exists (`user_status`)
- Verify API permissions

## Performance

### Expected Times (1,051 contacts)
- **15 requests/second**: ~1.2 minutes
- **12 requests/second**: ~1.5 minutes (recommended)
- **10 requests/second**: ~1.8 minutes
- **5 requests/second**: ~3.5 minutes

### Memory Usage
- **Default chunk size**: 1,000 contacts
- **Reduce if needed**: `--chunk-size 500`
- **Single worker**: `--max-workers 1`

## Security Notes

### Access Tokens
- Store tokens securely
- Use environment variables
- Rotate tokens regularly
- Limit API permissions

### Service Account
- Grant minimal permissions needed
- Don't commit JSON keys to git
- Use repository secrets in GitHub Actions

## Next Steps

1. **Test locally** with `./run_loader.sh`
2. **Set up cron** or GitHub Actions
3. **Monitor logs** for first few runs
4. **Adjust rate limits** if needed
5. **Set up alerts** for failures (optional)

## Support

### Debug Mode
```bash
python hubspot_loader.py --help
```

### Verbose Logging
```bash
export PYTHONPATH=. && python -c "
import logging
logging.basicConfig(level=logging.DEBUG)
from hubspot_loader import HubSpotBacklogLoader
"
```

The automation is now ready with append mode and incremental sync! 🎉 