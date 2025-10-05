# Deployment Guide - GoQuant Trading Information System

## 🚀 Quick Start Deployment

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Git (for cloning repository)
- Telegram account (for bot creation)

### 1. Environment Setup

#### Clone Repository
```bash
git clone <repository-url>
cd goquant-trading-system
```

#### Install Dependencies
```bash
# Run automated setup
python setup.py

# Or manual installation
pip install -r requirements.txt
```

#### Configure Environment
```bash
# Copy environment template
cp env_example.txt .env

# Edit configuration
nano .env
```

Required environment variables:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

### 2. Telegram Bot Setup

#### Create Bot with BotFather
1. Open Telegram and search for `@BotFather`
2. Send `/newbot` command
3. Follow instructions to create your bot
4. Copy the bot token to your `.env` file

#### Get Chat ID
1. Start a conversation with your bot
2. Send any message to the bot
3. Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
4. Find your chat ID in the response

### 3. Application Launch

#### Development Mode
```bash
# Start the application
python main.py
```

#### Production Mode
```bash
# Run with logging
python main.py > app.log 2>&1 &

# Or use nohup for persistent running
nohup python main.py > app.log 2>&1 &
```

## 🐳 Docker Deployment

### Dockerfile
```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p logs data cache

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Expose port (if needed for web interface)
EXPOSE 8000

# Run the application
CMD ["python", "main.py"]
```

### Docker Compose
```yaml
version: '3.8'

services:
  goquant-bot:
    build: .
    container_name: goquant-trading-bot
    restart: unless-stopped
    environment:
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID}
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
      - ./cache:/app/cache
    networks:
      - goquant-network

networks:
  goquant-network:
    driver: bridge
```

### Build and Run
```bash
# Build the image
docker build -t goquant-trading-bot .

# Run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f goquant-bot
```

## ☁️ Cloud Deployment

### AWS EC2 Deployment

#### Instance Setup
```bash
# Launch EC2 instance (Ubuntu 20.04 LTS)
# Connect via SSH
ssh -i your-key.pem ubuntu@your-instance-ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install python3 python3-pip git -y

# Clone repository
git clone <repository-url>
cd goquant-trading-system

# Install application
python3 setup.py
```

#### Systemd Service
Create `/etc/systemd/system/goquant-bot.service`:
```ini
[Unit]
Description=GoQuant Trading Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/goquant-trading-system
Environment=PATH=/home/ubuntu/goquant-trading-system/venv/bin
ExecStart=/home/ubuntu/goquant-trading-system/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### Enable and Start Service
```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service
sudo systemctl enable goquant-bot

# Start service
sudo systemctl start goquant-bot

# Check status
sudo systemctl status goquant-bot

# View logs
sudo journalctl -u goquant-bot -f
```

### Google Cloud Platform

#### Compute Engine Setup
```bash
# Create VM instance
gcloud compute instances create goquant-bot \
    --zone=us-central1-a \
    --machine-type=e2-medium \
    --image-family=ubuntu-2004-lts \
    --image-project=ubuntu-os-cloud

# SSH into instance
gcloud compute ssh goquant-bot --zone=us-central1-a

# Install and configure (same as AWS)
```

#### Cloud Run Deployment
```bash
# Build and push to Container Registry
gcloud builds submit --tag gcr.io/PROJECT_ID/goquant-bot

# Deploy to Cloud Run
gcloud run deploy goquant-bot \
    --image gcr.io/PROJECT_ID/goquant-bot \
    --platform managed \
    --region us-central1 \
    --set-env-vars TELEGRAM_BOT_TOKEN=your_token
```

### Azure Container Instances

#### Deploy Container
```bash
# Create resource group
az group create --name goquant-rg --location eastus

# Deploy container
az container create \
    --resource-group goquant-rg \
    --name goquant-bot \
    --image your-registry/goquant-bot \
    --environment-variables TELEGRAM_BOT_TOKEN=your_token
```

## 🔧 Configuration Management

### Environment Variables
```bash
# Production environment
export TELEGRAM_BOT_TOKEN="your_production_token"
export TELEGRAM_CHAT_ID="your_chat_id"
export LOG_LEVEL="INFO"
export DATABASE_PATH="/app/data/trading_bot.db"

# Development environment
export TELEGRAM_BOT_TOKEN="your_dev_token"
export LOG_LEVEL="DEBUG"
export DATABASE_PATH=":memory:"
```

### Configuration Files
```python
# config.py - Production settings
SUPPORTED_EXCHANGES = {
    'okx': 'OKX SPOT',
    'deribit': 'Deribit SPOT',
    'bybit': 'Bybit SPOT',
    'binance': 'Binance SPOT'
}

DEFAULT_UPDATE_INTERVAL = 5
DEFAULT_ARBITRAGE_THRESHOLD = 0.5
```

## 📊 Monitoring and Logging

### Log Management
```bash
# Log rotation configuration
sudo nano /etc/logrotate.d/goquant-bot

# Content:
/home/ubuntu/goquant-trading-system/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 ubuntu ubuntu
}
```

### Health Checks
```python
# health_check.py
import requests
import sys

def check_bot_health():
    try:
        # Check if bot is responding
        response = requests.get('http://localhost:8000/health', timeout=5)
        if response.status_code == 200:
            print("Bot is healthy")
            return True
        else:
            print("Bot health check failed")
            return False
    except Exception as e:
        print(f"Health check error: {e}")
        return False

if __name__ == "__main__":
    if not check_bot_health():
        sys.exit(1)
```

### Monitoring Script
```bash
#!/bin/bash
# monitor.sh

while true; do
    if ! pgrep -f "python main.py" > /dev/null; then
        echo "Bot is not running, restarting..."
        cd /home/ubuntu/goquant-trading-system
        python main.py > logs/bot.log 2>&1 &
    fi
    sleep 60
done
```

## 🔒 Security Considerations

### Firewall Configuration
```bash
# UFW firewall setup
sudo ufw enable
sudo ufw allow ssh
sudo ufw allow 8000/tcp  # If web interface is enabled
sudo ufw deny 22/tcp     # Disable SSH if not needed
```

### SSL/TLS Setup
```bash
# Install Certbot for SSL
sudo apt install certbot python3-certbot-nginx -y

# Obtain SSL certificate
sudo certbot --nginx -d your-domain.com
```

### Secrets Management
```bash
# Use AWS Secrets Manager
aws secretsmanager create-secret \
    --name goquant-bot-token \
    --secret-string "your-telegram-bot-token"

# Retrieve in application
import boto3
client = boto3.client('secretsmanager')
response = client.get_secret_value(SecretId='goquant-bot-token')
token = response['SecretString']
```

## 📈 Performance Optimization

### Resource Limits
```bash
# Docker resource limits
docker run --memory=512m --cpus=1.0 goquant-bot

# Systemd resource limits
[Service]
MemoryLimit=512M
CPUQuota=100%
```

### Database Optimization
```sql
-- Create indexes for better performance
CREATE INDEX idx_arbitrage_user_timestamp ON arbitrage_opportunities(user_id, timestamp);
CREATE INDEX idx_market_data_exchange_symbol ON market_data_cache(exchange, symbol);
CREATE INDEX idx_consolidated_symbol ON consolidated_market_view(symbol);
```

### Caching Strategy
```python
# Redis caching for production
import redis

redis_client = redis.Redis(
    host='localhost',
    port=6379,
    db=0,
    decode_responses=True
)

# Cache with TTL
redis_client.setex('market_data:btc-usdt', 30, json.dumps(data))
```

## 🚨 Troubleshooting

### Common Issues

#### Bot Not Responding
```bash
# Check bot status
sudo systemctl status goquant-bot

# Check logs
sudo journalctl -u goquant-bot -n 50

# Restart service
sudo systemctl restart goquant-bot
```

#### Database Issues
```bash
# Check database integrity
sqlite3 trading_bot.db "PRAGMA integrity_check;"

# Backup database
cp trading_bot.db trading_bot_backup.db

# Repair database
sqlite3 trading_bot.db ".recover" | sqlite3 trading_bot_recovered.db
```

#### Memory Issues
```bash
# Check memory usage
free -h
ps aux --sort=-%mem | head -10

# Clear cache
sudo sync && sudo sysctl vm.drop_caches=3
```

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python main.py

# Or modify config.py
LOG_LEVEL = 'DEBUG'
```

## 📋 Maintenance Checklist

### Daily Tasks
- [ ] Check bot status and logs
- [ ] Monitor system resources
- [ ] Verify API connectivity
- [ ] Review error logs

### Weekly Tasks
- [ ] Update dependencies
- [ ] Backup database
- [ ] Review performance metrics
- [ ] Check disk space

### Monthly Tasks
- [ ] Security updates
- [ ] Log rotation
- [ ] Performance optimization
- [ ] Documentation updates

## 🔄 Backup and Recovery

### Database Backup
```bash
#!/bin/bash
# backup.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/ubuntu/backups"
DB_PATH="/home/ubuntu/goquant-trading-system/trading_bot.db"

mkdir -p $BACKUP_DIR
sqlite3 $DB_PATH ".backup $BACKUP_DIR/trading_bot_$DATE.db"

# Keep only last 7 days of backups
find $BACKUP_DIR -name "trading_bot_*.db" -mtime +7 -delete
```

### Automated Backup
```bash
# Add to crontab
crontab -e

# Daily backup at 2 AM
0 2 * * * /home/ubuntu/goquant-trading-system/backup.sh
```

### Recovery Procedure
```bash
# Stop the bot
sudo systemctl stop goquant-bot

# Restore database
cp /home/ubuntu/backups/trading_bot_20231201_020000.db trading_bot.db

# Start the bot
sudo systemctl start goquant-bot
```

---

This deployment guide provides comprehensive instructions for deploying the GoQuant Trading Information System across various environments and platforms.
