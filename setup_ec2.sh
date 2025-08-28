#!/bin/bash
set -euo pipefail

echo "🚀 Setting up EC2 instance for HubSpot ETL automation..."

# Update system
echo "📦 Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
echo "🐍 Installing Python and dependencies..."
sudo apt install -y python3 python3-pip python3-venv git curl wget unzip

# Install system dependencies for Google API
echo "🔧 Installing system dependencies..."
sudo apt install -y build-essential libssl-dev libffi-dev python3-dev

# Create application directory
echo "📁 Setting up application directory..."
APP_DIR="/opt/hubspot-etl"
sudo mkdir -p $APP_DIR
sudo chown $USER:$USER $APP_DIR
cd $APP_DIR

# Clone or copy your code here
echo "📋 Setting up application code..."
# Note: You'll need to copy your code here or clone from git

# Create Python virtual environment
echo "🔧 Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python packages
echo "📦 Installing Python packages..."
pip install --upgrade pip
pip install requests pandas google-api-python-client google-auth google-auth-oauthlib tqdm

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p logs csvs config

# Create systemd service for automation
echo "⚙️ Creating systemd service..."
sudo tee /etc/systemd/system/hubspot-etl.service > /dev/null <<EOF
[Unit]
Description=HubSpot ETL Service
After=network.target

[Service]
Type=oneshot
User=$USER
WorkingDirectory=$APP_DIR
ExecStart=$APP_DIR/venv/bin/python $APP_DIR/hubspot_loader.py --token %i --spreadsheet-id %i --service-account %i --mode append --incremental --output csvs/hubspot_user_status_backlog_$(date +%%Y%%m%%d_%%H%%M%%S).csv
StandardOutput=append:$APP_DIR/logs/hubspot-etl.log
StandardError=append:$APP_DIR/logs/hubspot-etl.log

[Install]
WantedBy=multi-user.target
EOF

# Create timer for every 2 hours
echo "⏰ Creating systemd timer..."
sudo tee /etc/systemd/system/hubspot-etl.timer > /dev/null <<EOF
[Unit]
Description=Run HubSpot ETL every 2 hours
Requires=hubspot-etl.service

[Timer]
Unit=hubspot-etl.service
OnCalendar=*/2:00:00
Persistent=true

[Install]
WantedBy=timers.target
EOF

# Create cron alternative (if you prefer cron over systemd)
echo "⏰ Setting up cron job..."
CRON_JOB="0 */2 * * * cd $APP_DIR && $APP_DIR/venv/bin/python $APP_DIR/hubspot_loader.py --token YOUR_TOKEN --spreadsheet-id YOUR_SHEET_ID --service-account config/service_account.json --mode append --incremental --output csvs/hubspot_user_status_backlog_\$(date +%Y%m%d_%H%M%S).csv >> $APP_DIR/logs/cron.log 2>&1"

echo "📝 Add this to your crontab (crontab -e):"
echo "$CRON_JOB"

# Create log rotation
echo "📋 Setting up log rotation..."
sudo tee /etc/logrotate.d/hubspot-etl > /dev/null <<EOF
$APP_DIR/logs/*.log {
    daily
    missingok
    rotate 7
    compress
    notifempty
    create 644 $USER $USER
}
EOF

# Create environment file template
echo "🔐 Creating environment file template..."
tee .env.template > /dev/null <<EOF
# HubSpot Configuration
HUBSPOT_TOKEN=your_hubspot_token_here
SPREADSHEET_ID=your_google_sheet_id_here

# Google Service Account
SERVICE_ACCOUNT_FILE=config/service_account.json

# ETL Configuration
PROPERTY_NAME=user_status
RATE_LIMIT=12
MAX_WORKERS=2
MODE=append
INCREMENTAL=true
EOF

echo "📋 Copy .env.template to .env and fill in your values:"
echo "cp .env.template .env"
echo "nano .env"

# Create startup script
echo "🚀 Creating startup script..."
tee run_etl.sh > /dev/null <<EOF
#!/bin/bash
set -euo pipefail

# Load environment variables
source .env

# Run ETL
./venv/bin/python hubspot_loader.py \\
  --token "\$HUBSPOT_TOKEN" \\
  --spreadsheet-id "\$SPREADSHEET_ID" \\
  --service-account "\$SERVICE_ACCOUNT_FILE" \\
  --property "\$PROPERTY_NAME" \\
  --rate-limit "\$RATE_LIMIT" \\
  --max-workers "\$MAX_WORKERS" \\
  --mode "\$MODE" \\
  --incremental \\
  --output "csvs/hubspot_user_status_backlog_\$(date +%Y%m%d_%H%M%S).csv"
EOF

chmod +x run_etl.sh

# Create monitoring script
echo "📊 Creating monitoring script..."
tee check_status.sh > /dev/null <<EOF
#!/bin/bash
echo "🔍 HubSpot ETL Status Check"
echo "=========================="
echo "Last run: \$(ls -la logs/ | grep -E "hubspot-etl|cron" | tail -1)"
echo "Recent logs:"
tail -20 logs/*.log 2>/dev/null | grep -E "(Starting|completed|failed|Error)" | tail -10
echo ""
echo "CSV files:"
ls -la csvs/ | tail -5
echo ""
echo "Disk usage:"
df -h .
EOF

chmod +x check_status.sh

echo ""
echo "✅ EC2 setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Copy your HubSpot ETL code to $APP_DIR"
echo "2. Copy your service_account.json to $APP_DIR/config/"
echo "3. Copy .env.template to .env and fill in your values"
echo "4. Test with: ./run_etl.sh"
echo "5. Enable automation: sudo systemctl enable hubspot-etl.timer"
echo "6. Start automation: sudo systemctl start hubspot-etl.timer"
echo ""
echo "📊 Monitor with: ./check_status.sh"
echo "📝 View logs: tail -f logs/*.log" 