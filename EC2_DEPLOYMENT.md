# EC2 Deployment Guide for HubSpot ETL

## Overview
This guide walks you through deploying the HubSpot ETL automation on an AWS EC2 instance with append mode and incremental sync.

## Prerequisites

### AWS Setup
- AWS account with EC2 access
- Key pair for SSH access
- Security group configured

### API Access
- HubSpot private app access token
- Google service account JSON key
- Google Sheets ID

## Step 1: Launch EC2 Instance

### Instance Specifications
```
Type: t3.small or t3.medium
OS: Ubuntu 22.04 LTS
Storage: 20GB+ GP3
Security Group: Allow SSH (port 22) from your IP
```

### Launch Commands
```bash
# Launch instance
aws ec2 run-instances \
  --image-id ami-0c7217cdde317cfec \
  --count 1 \
  --instance-type t3.small \
  --key-name your-key-pair \
  --security-group-ids sg-xxxxxxxxx \
  --subnet-id subnet-xxxxxxxxx \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=hubspot-etl}]'
```

## Step 2: Connect and Setup

### SSH Connection
```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
```

### Run Setup Script
```bash
# Download setup script
curl -O https://raw.githubusercontent.com/your-repo/hubspot-etl/main/setup_ec2.sh

# Make executable and run
chmod +x setup_ec2.sh
./setup_ec2.sh
```

## Step 3: Deploy Your Code

### Option A: Git Clone
```bash
cd /opt/hubspot-etl
git clone https://github.com/your-username/hubspot-etl.git .
```

### Option B: SCP Upload
```bash
# From your local machine
scp -i your-key.pem -r hubspot_loader.py ubuntu@your-ec2-ip:/opt/hubspot-etl/
scp -i your-key.pem service_account.json ubuntu@your-ec2-ip:/opt/hubspot-etl/config/
```

### Option C: AWS Systems Manager
```bash
# Use AWS CLI to copy files
aws s3 cp hubspot_loader.py s3://your-bucket/
aws ssm send-command \
  --instance-ids i-xxxxxxxxx \
  --document-name "AWS-RunShellScript" \
  --parameters 'commands=["aws s3 cp s3://your-bucket/hubspot_loader.py /opt/hubspot-etl/"]'
```

## Step 4: Configure Environment

### Create Environment File
```bash
cd /opt/hubspot-etl
cp .env.template .env
nano .env
```

### Fill in Configuration
```bash
# HubSpot Configuration
HUBSPOT_TOKEN=pat-na1-your-actual-token
SPREADSHEET_ID=1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms

# Google Service Account
SERVICE_ACCOUNT_FILE=config/service_account.json

# ETL Configuration
PROPERTY_NAME=user_status
RATE_LIMIT=12
MAX_WORKERS=2
MODE=append
INCREMENTAL=true
```

### Upload Service Account Key
```bash
# From your local machine
scp -i your-key.pem service_account.json ubuntu@your-ec2-ip:/opt/hubspot-etl/config/
```

## Step 5: Test Deployment

### Test ETL Script
```bash
cd /opt/hubspot-etl
./run_etl.sh
```

### Check Logs
```bash
tail -f logs/*.log
```

### Verify Google Sheets
- Check your Google Sheet for new data
- Verify append mode is working

## Step 6: Enable Automation

### Option A: Systemd Timer (Recommended)
```bash
# Enable and start timer
sudo systemctl enable hubspot-etl.timer
sudo systemctl start hubspot-etl.timer

# Check status
sudo systemctl status hubspot-etl.timer
sudo systemctl list-timers
```

### Option B: Cron Job
```bash
# Edit crontab
crontab -e

# Add this line (runs every 2 hours)
0 */2 * * * cd /opt/hubspot-etl && ./run_etl.sh >> logs/cron.log 2>&1

# Check crontab
crontab -l
```

## Step 7: Monitoring and Maintenance

### Check Status
```bash
./check_status.sh
```

### View Logs
```bash
# Recent logs
tail -50 logs/*.log

# Follow logs in real-time
tail -f logs/*.log

# Search for errors
grep -i error logs/*.log
```

### Monitor Resources
```bash
# Disk usage
df -h

# Memory usage
free -h

# Process status
ps aux | grep hubspot
```

## Troubleshooting

### Common Issues

#### Permission Denied
```bash
# Fix file permissions
sudo chown -R ubuntu:ubuntu /opt/hubspot-etl
chmod +x /opt/hubspot-etl/*.sh
```

#### Python Path Issues
```bash
# Activate virtual environment
source /opt/hubspot-etl/venv/bin/activate

# Check Python path
which python
python --version
```

#### Google Sheets API Errors
```bash
# Verify service account
cat config/service_account.json | jq '.client_email'

# Check spreadsheet sharing
# Ensure service account email has Editor access
```

#### HubSpot API Errors
```bash
# Test token
curl -H "Authorization: Bearer YOUR_TOKEN" \
  "https://api.hubapi.com/crm/v3/properties/contacts/user_status"
```

### Debug Mode
```bash
# Run with verbose logging
cd /opt/hubspot-etl
source venv/bin/activate
python hubspot_loader.py --help
```

## Security Best Practices

### IAM Roles
```bash
# Attach minimal IAM role to EC2
# Only permissions needed for your specific use case
```

### Network Security
```bash
# Restrict SSH access to your IP only
# Use security groups to limit access
```

### Secrets Management
```bash
# Consider using AWS Secrets Manager for tokens
# Or AWS Systems Manager Parameter Store
```

## Backup and Recovery

### Backup Scripts
```bash
# Create backup script
cat > backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/backups/hubspot-etl"
mkdir -p $BACKUP_DIR
tar -czf $BACKUP_DIR/hubspot-etl-$(date +%Y%m%d).tar.gz /opt/hubspot-etl
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete
EOF

chmod +x backup.sh
```

### Recovery Process
```bash
# Restore from backup
cd /opt
sudo rm -rf hubspot-etl
sudo tar -xzf /opt/backups/hubspot-etl/hubspot-etl-YYYYMMDD.tar.gz
sudo chown -R ubuntu:ubuntu hubspot-etl
```

## Scaling Considerations

### Vertical Scaling
```bash
# Upgrade instance type if needed
# t3.small → t3.medium → t3.large
```

### Horizontal Scaling
```bash
# Consider multiple instances for different regions
# Use load balancer for distribution
```

### Performance Tuning
```bash
# Adjust rate limits based on HubSpot quotas
# Optimize chunk sizes for memory usage
# Monitor API response times
```

## Cost Optimization

### Instance Scheduling
```bash
# Stop instance when not needed
# Use AWS Instance Scheduler
# Consider Spot instances for non-critical workloads
```

### Storage Optimization
```bash
# Clean up old logs and CSVs
# Use lifecycle policies
# Monitor storage costs
```

## Next Steps

1. **Test locally** with `test_append_mode.py`
2. **Deploy to EC2** using this guide
3. **Monitor first few runs** for any issues
4. **Set up alerts** for failures (CloudWatch)
5. **Document any customizations** made

## Support

### AWS Support
- EC2 issues: AWS Support
- IAM issues: AWS Support
- Network issues: AWS Support

### Application Support
- Check logs: `tail -f logs/*.log`
- Run tests: `./test_append_mode.py`
- Debug mode: `python hubspot_loader.py --help`

Your HubSpot ETL automation is now ready to run on EC2! 🚀 