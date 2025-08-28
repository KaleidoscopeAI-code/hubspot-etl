# HubSpot ETL with Google Sheets Integration

Automated HubSpot data extraction and Google Sheets synchronization with append mode and incremental sync capabilities.

## 🚀 Features

- **HubSpot Integration**: Extract contact property history via HubSpot API
- **Google Sheets Export**: Automatic sync to Google Sheets with append/overwrite modes
- **Incremental Sync**: Only fetch data since last sync for efficiency
- **Rate Limiting**: Respects HubSpot's 15 requests/second API limit
- **Automation Ready**: Cron jobs, systemd timers, and GitHub Actions support
- **Error Handling**: Comprehensive logging and retry mechanisms

## 📊 What It Does

This ETL pipeline extracts the `user_status` property history from HubSpot contacts and automatically syncs it to Google Sheets every 2 hours. It's designed to:

- Track changes in user status over time
- Maintain historical data in Google Sheets
- Run automatically without manual intervention
- Handle API rate limits gracefully
- Provide detailed logging and monitoring

## 🛠️ Prerequisites

### Required APIs
- **HubSpot Private App**: For accessing contact data
- **Google Sheets API**: For spreadsheet integration
- **Google Service Account**: For authentication

### Required Files
- `service_account.json`: Google service account credentials
- HubSpot access token
- Google Sheets ID

## 🚀 Quick Start

### 1. Install Dependencies
```bash
# Create virtual environment
python -m venv myenv
source myenv/bin/activate  # On Windows: myenv\Scripts\activate

# Install packages
pip install -r requirements.txt
```

### 2. Configure Credentials
```bash
# Copy service account file
cp service_account.json.example service_account.json
# Edit with your actual credentials

# Set environment variables
export HUBSPOT_ACCESS_TOKEN="your_token_here"
export SPREADSHEET_ID="your_sheet_id_here"
```

### 3. Test the Setup
```bash
# Test Google Sheets connection
python test_google_sheets.py service_account.json YOUR_SHEET_ID

# Test append mode functionality
python test_append_mode.py

# Test data preparation
python test_sheets_export.py
```

### 4. Run ETL
```bash
# Basic run
python hubspot_loader.py \
  --token "your_token" \
  --spreadsheet-id "sheet_id" \
  --service-account "service_account.json"

# With append mode and incremental sync
python hubspot_loader.py \
  --token "your_token" \
  --spreadsheet-id "sheet_id" \
  --service-account "service_account.json" \
  --mode append \
  --incremental
```

## 🔧 Configuration

### Command Line Options
```bash
--token              HubSpot access token (required)
--property           Property name to extract (default: user_status)
--spreadsheet-id     Google Sheets ID (required for sheets export)
--service-account    Service account JSON file path
--mode               Export mode: overwrite or append (default: overwrite)
--incremental        Enable incremental sync from last run
--rate-limit         Max requests per second (default: 15)
--max-workers        Parallel processing threads (default: 2)
--start-date         History start date (default: 2025-07-01)
--output             CSV output filename
```

### Environment Variables
```bash
HUBSPOT_TOKEN=pat-na1-your-token
SPREADSHEET_ID=your_google_sheet_id
SERVICE_ACCOUNT_FILE=service_account.json
PROPERTY_NAME=user_status
RATE_LIMIT=12
MAX_WORKERS=2
MODE=append
INCREMENTAL=true
```

## 🚀 Automation

### Local Cron Job
```bash
# Add to crontab (runs every 2 hours)
0 */2 * * * /path/to/run_loader.sh
```

### GitHub Actions
The repository includes a GitHub Actions workflow that runs every 2 hours:
- Automatically syncs to Google Sheets
- Uploads CSV artifacts
- Runs on GitHub's infrastructure

### EC2 Deployment
Complete EC2 setup scripts and deployment guide included:
- Automated environment setup
- Systemd timer configuration
- Monitoring and logging scripts

## 📁 Project Structure

```
├── hubspot_loader.py          # Main ETL script
├── test_*.py                  # Test scripts
├── run_loader.sh              # Automation script
├── setup_ec2.sh               # EC2 setup script
├── requirements.txt            # Python dependencies
├── .github/workflows/         # GitHub Actions
├── docs/                      # Documentation
└── examples/                  # Usage examples
```

## 🔍 Monitoring

### Log Files
- `hubspot_loader.log`: Application logs
- `hubspot_cron_*.log`: Cron job logs
- `hubspot_user_status_*.csv`: Data exports

### Status Check
```bash
# Check recent runs
./check_status.sh

# Monitor logs in real-time
tail -f logs/*.log

# View processing statistics
grep -E "(Starting|completed|failed)" logs/*.log
```

## 🧪 Testing

### Run All Tests
```bash
# Test append mode
python test_append_mode.py

# Test Google Sheets export
python test_sheets_export.py

# Test rate limiting
python test_rate_limiting.py
```

### Test Google Sheets Connection
```bash
python test_google_sheets.py service_account.json YOUR_SHEET_ID
```

## 🚨 Troubleshooting

### Common Issues

#### Rate Limiting
- Reduce `--rate-limit` value
- Reduce `--max-workers` to 1
- Check HubSpot API quotas

#### Google Sheets Errors
- Verify service account has Editor access
- Check spreadsheet ID is correct
- Ensure JSON key file is valid

#### HubSpot Errors
- Verify access token is valid
- Check property exists (`user_status`)
- Verify API permissions

### Debug Mode
```bash
# Enable verbose logging
export PYTHONPATH=. && python -c "
import logging
logging.basicConfig(level=logging.DEBUG)
from hubspot_loader import HubSpotBacklogLoader
"
```

## 📚 Documentation

- [Automation Setup Guide](AUTOMATION_SETUP.md)
- [EC2 Deployment Guide](EC2_DEPLOYMENT.md)
- [Rate Limiting Improvements](RATE_LIMITING_IMPROVEMENTS.md)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

### Getting Help
- Check the troubleshooting section above
- Review the logs for error details
- Test individual components with test scripts

### Reporting Issues
- Include error messages and logs
- Describe your environment and setup
- Provide steps to reproduce the issue

---

**Happy ETL-ing! 🎉**

Built with ❤️ for automated data workflows. 