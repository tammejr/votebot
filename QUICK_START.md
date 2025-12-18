# ⚡ Quick Start - Deployment Checklist

## On Your Local Machine (VS Code + Git Bash)

### 1. GitHub Setup (5 minutes)
```bash
# Open Git Bash in project folder
cd /c/Users/Nate/Desktop/vote

# Initialize git (if not done)
git init

# Add .gitignore (already exists, but verify)
# Make sure .env is in .gitignore!

# Add and commit
git add .
git commit -m "Initial commit"

# Add remote (get URL from GitHub)
git remote add origin git@github.com:YOUR_USERNAME/REPO_NAME.git

# Push
git push -u origin main
```

### 2. Get Your Server Ready
- ✅ Create Hetzner server (Ubuntu 22.04)
- ✅ Note the IP address
- ✅ Get root password or add SSH key

---

## On Hetzner Server (SSH)

### 3. First Time Setup (10 minutes)
```bash
# Connect
ssh root@YOUR_SERVER_IP

# Update system
apt update && apt upgrade -y

# Install essentials
apt install -y python3 python3-pip python3-venv postgresql postgresql-contrib git

# Setup database
sudo -u postgres psql
CREATE DATABASE vote_bot;
CREATE USER vote_user WITH PASSWORD 'STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON DATABASE vote_bot TO vote_user;
\q
```

### 4. Deploy Code (5 minutes)
```bash
# Clone repo
cd ~
git clone git@github.com:YOUR_USERNAME/REPO_NAME.git
cd REPO_NAME

# Setup Python
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Create .env
nano .env
# Paste your BOT_TOKEN, DATABASE_URL, ADMIN_USER_IDS
# Save: Ctrl+X, Y, Enter
```

### 5. Create Service (3 minutes)
```bash
# Create service file
sudo nano /etc/systemd/system/telegram-bot.service

# Paste service config (see DEPLOYMENT_GUIDE.md)
# Save and exit

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable telegram-bot.service
sudo systemctl start telegram-bot.service

# Check status
sudo systemctl status telegram-bot.service
```

### 6. Verify It Works
```bash
# Check logs
sudo journalctl -u telegram-bot.service -f

# Test in Telegram: Send /start to your bot
```

---

## 🎯 That's It!

Your bot is now live! 🚀

**Total time**: ~20 minutes

**Need detailed steps?** See `DEPLOYMENT_GUIDE.md`

