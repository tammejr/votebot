# 🚀 Complete Deployment Guide - GitHub to Hetzner

This guide will walk you through deploying your Telegram voting bot to Hetzner cloud server.

## Prerequisites

- ✅ VS Code installed
- ✅ Git Bash installed
- ✅ GitHub account
- ✅ Hetzner account with a server
- ✅ Telegram Bot Token ready

---

## Part 1: GitHub Setup

### Step 1: Create GitHub Repository

1. **Go to GitHub.com** and sign in
2. Click the **"+"** icon in top right → **"New repository"**
3. Fill in:
   - **Repository name**: `telegram-vote-bot` (or your choice)
   - **Description**: "Telegram Bot for Best Troller Voting"
   - **Visibility**: Private (recommended) or Public
   - **DO NOT** check "Initialize with README" (we have files already)
4. Click **"Create repository"**

### Step 2: Generate SSH Key (if you don't have one)

1. **Open Git Bash**
2. Run this command (replace with your email):
   ```bash
   ssh-keygen -t ed25519 -C "your_email@example.com"
   ```
3. Press Enter to accept default location
4. **Optionally** set a passphrase (or press Enter for no passphrase)
5. Your key is saved at: `~/.ssh/id_ed25519.pub`

### Step 3: Add SSH Key to GitHub

1. **Copy your public key**:
   ```bash
   cat ~/.ssh/id_ed25519.pub
   ```
2. Copy the entire output (starts with `ssh-ed25519...`)
3. **Go to GitHub** → Click your profile → **Settings**
4. Click **"SSH and GPG keys"** → **"New SSH key"**
5. **Title**: "My Laptop" or "Hetzner Server"
6. **Key**: Paste your copied key
7. Click **"Add SSH key"**

### Step 4: Initialize Git and Push to GitHub

1. **Open Git Bash** in your project folder:
   ```bash
   cd /c/Users/Nate/Desktop/vote
   ```

2. **Initialize Git** (if not already done):
   ```bash
   git init
   ```

3. **Add all files**:
   ```bash
   git add .
   ```

4. **Create .gitignore** (if not exists):
   ```bash
   echo ".env" >> .gitignore
   echo "__pycache__/" >> .gitignore
   echo "*.pyc" >> .gitignore
   echo ".venv/" >> .gitignore
   ```

5. **Commit files**:
   ```bash
   git commit -m "Initial commit: Telegram voting bot"
   ```

6. **Add remote repository** (replace with YOUR repo URL):
   ```bash
   git remote add origin git@github.com:YOUR_USERNAME/telegram-vote-bot.git
   ```
   > Get your repo URL from GitHub: Click "Code" → "SSH" tab

7. **Push to GitHub**:
   ```bash
   git branch -M main
   git push -u origin main
   ```

8. **Verify**: Go to GitHub and check your files are there!

---

## Part 2: Hetzner Server Setup

### Step 5: Create Hetzner Server

1. **Login to Hetzner Cloud Console**: https://console.hetzner.cloud
2. Click **"New Project"** → Name it "Telegram Bot"
3. Click **"Add Server"**
4. **Configure**:
   - **Location**: Choose closest to you
   - **Image**: Ubuntu 22.04 (or latest)
   - **Type**: CX11 (1 vCPU, 2GB RAM) - minimum
   - **SSH Keys**: Add your SSH key (or use password)
   - **Name**: `telegram-bot-server`
5. Click **"Create & Buy Now"**
6. **Note the IP address** (e.g., `123.45.67.89`)

### Step 6: Connect to Hetzner Server

1. **Open Git Bash** and connect:
   ```bash
   ssh root@YOUR_SERVER_IP
   ```
   > Replace `YOUR_SERVER_IP` with your actual IP

2. **If first time**, type `yes` to accept fingerprint
3. **Enter password** (if you used password auth)

### Step 7: Update Server and Install Dependencies

Run these commands on your Hetzner server:

```bash
# Update system
apt update && apt upgrade -y

# Install Python 3.11+ and pip
apt install -y python3 python3-pip python3-venv

# Install PostgreSQL
apt install -y postgresql postgresql-contrib

# Install Git
apt install -y git

# Install systemd (usually pre-installed)
# Verify it's installed
systemctl --version
```

### Step 8: Setup PostgreSQL Database

```bash
# Switch to postgres user
sudo -u postgres psql

# Inside PostgreSQL, run:
CREATE DATABASE vote_bot;
CREATE USER vote_user WITH PASSWORD 'YOUR_SECURE_PASSWORD_HERE';
GRANT ALL PRIVILEGES ON DATABASE vote_bot TO vote_user;
\q
```

**Remember your password!** You'll need it for `.env` file.

### Step 9: Create Non-Root User (Recommended)

```bash
# Create new user
adduser botuser
# Follow prompts to set password

# Add to sudo group
usermod -aG sudo botuser

# Switch to new user
su - botuser
```

---

## Part 3: Deploy Your Code

### Step 10: Clone Repository on Server

```bash
# Make sure you're in home directory
cd ~

# Clone your repository
git clone git@github.com:YOUR_USERNAME/telegram-vote-bot.git

# Or use HTTPS if SSH doesn't work:
# git clone https://github.com/YOUR_USERNAME/telegram-vote-bot.git

# Navigate to project
cd telegram-vote-bot
```

### Step 11: Setup Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 12: Create Environment File

```bash
# Create .env file
nano .env
```

**Add these lines** (replace with your actual values):
```
BOT_TOKEN=your_bot_token_from_botfather
DATABASE_URL=postgresql://vote_user:YOUR_SECURE_PASSWORD@localhost:5432/vote_bot
ADMIN_USER_IDS=123456789,987654321
```

**Save and exit**: `Ctrl+X`, then `Y`, then `Enter`

### Step 13: Test Bot Locally

```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Test run (press Ctrl+C to stop)
python bot.py
```

If it works, you'll see "Bot starting..." and no errors!

---

## Part 4: Run Bot as Service (Auto-Start)

### Step 14: Create Systemd Service

```bash
# Create service file
sudo nano /etc/systemd/system/telegram-bot.service
```

**Paste this content** (adjust paths if needed):
```ini
[Unit]
Description=Telegram Voting Bot
After=network.target postgresql.service

[Service]
Type=simple
User=botuser
WorkingDirectory=/home/botuser/telegram-vote-bot
Environment="PATH=/home/botuser/telegram-vote-bot/venv/bin"
ExecStart=/home/botuser/telegram-vote-bot/venv/bin/python /home/botuser/telegram-vote-bot/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Save**: `Ctrl+X`, `Y`, `Enter`

### Step 15: Enable and Start Service

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service (starts on boot)
sudo systemctl enable telegram-bot.service

# Start service
sudo systemctl start telegram-bot.service

# Check status
sudo systemctl status telegram-bot.service
```

**You should see**: `active (running)` in green!

### Step 16: View Bot Logs

```bash
# View live logs
sudo journalctl -u telegram-bot.service -f

# View last 50 lines
sudo journalctl -u telegram-bot.service -n 50

# Exit logs: Press Ctrl+C
```

---

## Part 5: Maintenance Commands

### Useful Commands

```bash
# Stop bot
sudo systemctl stop telegram-bot.service

# Start bot
sudo systemctl start telegram-bot.service

# Restart bot
sudo systemctl restart telegram-bot.service

# Check status
sudo systemctl status telegram-bot.service

# View logs
sudo journalctl -u telegram-bot.service -f

# Update code from GitHub
cd ~/telegram-vote-bot
git pull origin main
sudo systemctl restart telegram-bot.service
```

---

## Part 6: Security & Firewall

### Step 17: Setup Firewall

```bash
# Install UFW (if not installed)
sudo apt install ufw

# Allow SSH
sudo ufw allow 22/tcp

# Allow HTTP/HTTPS (if needed later)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Enable firewall
sudo ufw enable

# Check status
sudo ufw status
```

### Step 18: Secure PostgreSQL

```bash
# Edit PostgreSQL config
sudo nano /etc/postgresql/14/main/pg_hba.conf

# Find this line:
# host    all             all             0.0.0.0/0               md5

# Change to (only allow local):
host    all             all             127.0.0.1/32            md5

# Restart PostgreSQL
sudo systemctl restart postgresql
```

---

## Part 7: Troubleshooting

### Bot Not Starting?

1. **Check logs**:
   ```bash
   sudo journalctl -u telegram-bot.service -n 100
   ```

2. **Check database connection**:
   ```bash
   sudo -u postgres psql -d vote_bot -c "SELECT 1;"
   ```

3. **Check .env file**:
   ```bash
   cat ~/telegram-vote-bot/.env
   ```

4. **Test manually**:
   ```bash
   cd ~/telegram-vote-bot
   source venv/bin/activate
   python bot.py
   ```

### Common Issues

**Issue**: "Permission denied"
- **Fix**: Check file permissions: `chmod +x bot.py`

**Issue**: "Database connection failed"
- **Fix**: Verify DATABASE_URL in .env matches PostgreSQL setup

**Issue**: "Module not found"
- **Fix**: Make sure virtual environment is activated and dependencies installed

**Issue**: "Bot token invalid"
- **Fix**: Double-check BOT_TOKEN in .env file

---

## Part 8: Update Code (Future)

When you make changes:

```bash
# On your local machine (VS Code)
git add .
git commit -m "Your update message"
git push origin main

# On server
cd ~/telegram-vote-bot
git pull origin main
source venv/bin/activate
pip install -r requirements.txt  # If new dependencies
sudo systemctl restart telegram-bot.service
```

---

## Quick Reference

### Local Machine (VS Code + Git Bash)
```bash
cd /c/Users/Nate/Desktop/vote
git add .
git commit -m "Update message"
git push origin main
```

### Server (SSH)
```bash
ssh botuser@YOUR_SERVER_IP
cd ~/telegram-vote-bot
git pull origin main
sudo systemctl restart telegram-bot.service
```

---

## ✅ Checklist

- [ ] GitHub repository created
- [ ] SSH key added to GitHub
- [ ] Code pushed to GitHub
- [ ] Hetzner server created
- [ ] Connected to server via SSH
- [ ] PostgreSQL installed and configured
- [ ] Code cloned on server
- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] .env file created with correct values
- [ ] Bot tested manually
- [ ] Systemd service created
- [ ] Bot running as service
- [ ] Bot responding in Telegram

---

## 🎉 You're Done!

Your bot should now be running 24/7 on Hetzner! 

**Test it**: Send `/start` to your bot in Telegram.

**Monitor it**: Use `sudo journalctl -u telegram-bot.service -f` to watch logs.

**Need help?** Check the logs first, then review the troubleshooting section.

