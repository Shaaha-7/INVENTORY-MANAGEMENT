# GroceryPOS AI — Production Deployment Guide

**Enterprise-Grade Inventory Management System with AI-Powered Forecasting**

---

## Pre-Deployment Checklist

- [ ] Server with ≥4GB RAM, 2 CPU cores, 20GB storage
- [ ] Ubuntu 20.04+ or Debian 11+ (or Docker-compatible OS)
- [ ] Domain name pointed to server IP (for SSL)
- [ ] Firewall configured (ports 80, 443, 8501)
- [ ] Backup strategy in place

---

## Method 1: Docker Deployment (Recommended)

### Step 1: Install Docker & Docker Compose

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" \
  -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Verify installation
docker --version
docker-compose --version
```

### Step 2: Clone Repository

```bash
git clone https://github.com/Shaaha-7/grocerypos-ai.git
cd grocerypos-ai
```

### Step 3: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Generate secure secret key
openssl rand -hex 32

# Edit .env and set:
nano .env
```

**Critical settings to change:**
```env
SECRET_KEY=your-generated-secret-key-from-openssl
DB_PASSWORD=strong-database-password-here
ENVIRONMENT=production
DEBUG=false
DEMO_MODE=false  # Set true for testing
```

### Step 4: Launch Application

```bash
# Build and start services
docker-compose up -d

# Check logs
docker-compose logs -f grocerypos-ai

# Verify health
curl http://localhost:8501/_stcore/health
```

### Step 5: Access Application

Open browser: `http://your-server-ip:8501`

**Default credentials:**
- **Admin:** `admin` / `admin123`
- **Manager:** `manager` / `manager123`
- **Cashier:** `cashier` / `cashier123`

**CRITICAL:** Change all default passwords immediately after first login!

---

## Method 2: SSL/TLS with Let's Encrypt

### Step 1: Install Certbot

```bash
sudo apt update
sudo apt install certbot python3-certbot-nginx -y
```

### Step 2: Obtain SSL Certificate

```bash
sudo certbot certonly --standalone -d grocerypos.ai -d www.grocerypos.ai
```

### Step 3: Configure Nginx

```bash
# Copy SSL certificates to project
sudo mkdir -p ssl
sudo cp /etc/letsencrypt/live/grocerypos.ai/fullchain.pem ssl/
sudo cp /etc/letsencrypt/live/grocerypos.ai/privkey.pem ssl/

# Update nginx.conf with your domain
nano nginx.conf

# Start with SSL
docker-compose up -d nginx
```

### Step 4: Auto-Renewal

```bash
# Add to crontab
sudo crontab -e

# Add this line:
0 3 * * * certbot renew --quiet && docker-compose restart nginx
```

---

## Method 3: Manual Installation (Ubuntu/Debian)

### Step 1: Install Dependencies

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3.11 python3.11-pip python3.11-venv postgresql-15 nginx -y
```

### Step 2: Create Virtual Environment

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 3: Setup PostgreSQL

```bash
sudo -u postgres psql

CREATE DATABASE grocerypos;
CREATE USER grocerypos WITH PASSWORD 'your-strong-password';
GRANT ALL PRIVILEGES ON DATABASE grocerypos TO grocerypos;
\q
```

Update `.env`:
```env
DB_TYPE=postgresql
DB_HOST=localhost
DB_PORT=5432
DB_NAME=grocerypos
DB_USER=grocerypos
DB_PASSWORD=your-strong-password
```

### Step 4: Initialize Database

```bash
python -c "from core.auth import init_db; init_db()"
```

### Step 5: Create Systemd Service

```bash
sudo nano /etc/systemd/system/grocerypos.service
```

Content:
```ini
[Unit]
Description=GroceryPOS AI
After=network.target postgresql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/grocerypos-ai
Environment="PATH=/var/www/grocerypos-ai/venv/bin"
ExecStart=/var/www/grocerypos-ai/venv/bin/streamlit run Login.py --server.port=8501 --server.address=0.0.0.0
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable grocerypos
sudo systemctl start grocerypos
sudo systemctl status grocerypos
```

---

## Database Management

### Backup Database

**SQLite:**
```bash
# Manual backup
cp data/grocerypos.db backups/grocerypos_$(date +%Y%m%d_%H%M%S).db

# Automated daily backup (add to crontab)
0 2 * * * cp /path/to/data/grocerypos.db /path/to/backups/grocerypos_$(date +\%Y\%m\%d).db
```

**PostgreSQL:**
```bash
# Manual backup
docker exec grocerypos_postgres pg_dump -U grocerypos grocerypos > backups/backup_$(date +%Y%m%d).sql

# Restore backup
docker exec -i grocerypos_postgres psql -U grocerypos grocerypos < backups/backup_20260315.sql
```

### Database Migrations

```bash
# Export current schema
sqlite3 data/grocerypos.db .schema > schema.sql

# Dump all data
sqlite3 data/grocerypos.db .dump > full_backup.sql
```

---

## User Management

### Create Users via CLI

```python
from core.auth import create_user

create_user(
    username="john.doe",
    password="SecurePass123!",
    full_name="John Doe",
    email="john@company.com",
    role="manager",  # admin, manager, cashier, viewer
    store_access="S01,S02",  # or "ALL"
    created_by="admin"
)
```

### Reset Admin Password

```python
from core.auth import update_user, hash_password

update_user("admin", password="NewSecurePassword123!")
```

---

## Troubleshooting

### Application Won't Start

```bash
# Check logs
docker-compose logs grocerypos-ai

# Common issues:
# 1. Port 8501 already in use
sudo lsof -i :8501
sudo kill -9 <PID>

# 2. Permission issues
sudo chown -R 1000:1000 data/ backups/ logs/

# 3. Database connection failed
docker-compose restart postgres
```

### Performance Issues

```bash
# Monitor resource usage
docker stats

# Increase memory limit in docker-compose.yml
services:
  grocerypos-ai:
    mem_limit: 4g
    cpus: 2
```

### SSL Certificate Issues

```bash
# Test certificate
sudo certbot certificates

# Renew manually
sudo certbot renew --force-renewal

# Check nginx config
sudo nginx -t
```

---

## Monitoring & Maintenance

### Health Checks

```bash
# Application health
curl http://localhost:8501/_stcore/health

# Database health (PostgreSQL)
docker exec grocerypos_postgres pg_isready

# Disk space
df -h
```

### Log Management

```bash
# View application logs
docker-compose logs -f grocerypos-ai --tail=100

# View nginx logs
docker-compose exec nginx tail -f /var/log/nginx/grocerypos_access.log

# Rotate logs
docker-compose exec grocerypos-ai find logs/ -name "*.log" -mtime +30 -delete
```

### Performance Monitoring

```bash
# Enable Streamlit profiling
streamlit run Login.py --server.enableCORS=false --server.enableXsrfProtection=false --server.enableProfiler=true
```

---

## Updates & Upgrades

### Update Application

```bash
# Pull latest code
git pull origin main

# Rebuild containers
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Run database migrations (if any)
docker-compose exec grocerypos-ai python migrations/migrate.py
```

### Rollback to Previous Version

```bash
# Stop current version
docker-compose down

# Checkout previous version
git checkout v1.9.0

# Restore database backup
cp backups/grocerypos_20260314.db data/grocerypos.db

# Restart
docker-compose up -d
```

---

## Security Hardening

### 1. Firewall Configuration

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS
sudo ufw enable
```

### 2. Fail2Ban for Brute Force Protection

```bash
sudo apt install fail2ban -y

# Create jail for repeated login failures
sudo nano /etc/fail2ban/jail.local
```

Content:
```ini
[grocerypos]
enabled = true
port = 8501
filter = grocerypos
logpath = /path/to/logs/grocerypos.log
maxretry = 5
bantime = 3600
```

### 3. Rate Limiting

Already configured in nginx.conf:
- Login: 5 requests/minute
- API: 60 requests/minute

### 4. Regular Security Audits

```bash
# Update packages monthly
sudo apt update && sudo apt upgrade -y

# Check for vulnerabilities
pip list --outdated
docker scan grocerypos-ai:latest
```

---

## Support & Contact

**Issues:** https://github.com/Shaaha-7/grocerypos-ai/issues

---

## License

MIT — see [LICENSE](LICENSE).
