#!/bin/bash
# Quick setup script for Hetzner server
# Run this on your Hetzner server after cloning the repo

echo "🚀 Setting up Telegram Voting Bot..."

# Update system
echo "📦 Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install dependencies
echo "📦 Installing Python and PostgreSQL..."
sudo apt install -y python3 python3-pip python3-venv postgresql postgresql-contrib git

# Setup PostgreSQL
echo "🗄️  Setting up PostgreSQL database..."
sudo -u postgres psql <<EOF
CREATE DATABASE vote_bot;
CREATE USER vote_user WITH PASSWORD 'CHANGE_THIS_PASSWORD';
GRANT ALL PRIVILEGES ON DATABASE vote_bot TO vote_user;
\q
EOF

# Create virtual environment
echo "🐍 Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python packages
echo "📦 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cat > .env <<EOF
BOT_TOKEN=your_bot_token_here
DATABASE_URL=postgresql://vote_user:CHANGE_THIS_PASSWORD@localhost:5432/vote_bot
ADMIN_USER_IDS=123456789,987654321
EOF
    echo "⚠️  Please edit .env file with your actual values!"
    echo "   Run: nano .env"
fi

# Setup systemd service
echo "⚙️  Setting up systemd service..."
sudo cp telegram-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable telegram-bot.service

echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "   1. Edit .env file: nano .env"
echo "   2. Start the bot: sudo systemctl start telegram-bot.service"
echo "   3. Check status: sudo systemctl status telegram-bot.service"
echo "   4. View logs: sudo journalctl -u telegram-bot.service -f"

