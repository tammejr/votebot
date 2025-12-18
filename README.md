# ⚽ 4-3-3 Troll Football - Best Troller Voting Bot

A Telegram bot for voting on the "Best Troller of 2025" with support for 30+ admin candidates, pagination, and real-time results.

## Features

- ✅ One vote per user (with option to change vote)
- ✅ Paginated admin list (6 admins per page) for easy browsing
- ✅ Real-time vote counting and live results
- ✅ Admin panel for managing candidates and voting status
- ✅ PostgreSQL database for reliable vote storage
- ✅ Beautiful UI with emojis and inline keyboards

## Setup

### 1. Prerequisites

- Python 3.8+
- PostgreSQL database
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))

### 2. Installation

```bash
# Clone or download the project
cd vote

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

1. Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

2. Edit `.env` and fill in your credentials:
```
BOT_TOKEN=your_bot_token_here
DATABASE_URL=postgresql://user:password@localhost:5432/vote_bot
ADMIN_USER_IDS=123456789,987654321
```

- `BOT_TOKEN`: Get from [@BotFather](https://t.me/botfather)
- `DATABASE_URL`: Your PostgreSQL connection string
- `ADMIN_USER_IDS`: Comma-separated list of Telegram user IDs who can use admin commands

### 4. Database Setup

1. **Create a PostgreSQL database:**
   ```sql
   CREATE DATABASE vote_bot;
   ```

2. **Option A: Use the default postgres user** (easiest for testing)
   - Update your `.env` file:
   ```
   DATABASE_URL=postgresql://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/vote_bot
   ```
   Replace `YOUR_POSTGRES_PASSWORD` with your PostgreSQL postgres user password.

3. **Option B: Create a new PostgreSQL user** (recommended for production)
   ```sql
   CREATE USER vote_user WITH PASSWORD 'your_secure_password';
   GRANT ALL PRIVILEGES ON DATABASE vote_bot TO vote_user;
   ```
   Then update your `.env`:
   ```
   DATABASE_URL=postgresql://vote_user:your_secure_password@localhost:5432/vote_bot
   ```

The bot will automatically create the required tables on first run.

### 5. Run the Bot

```bash
python bot.py
```

## Usage

### User Commands

- `/start` - Start voting and see the admin list

### Admin Commands

Only users listed in `ADMIN_USER_IDS` can use these:

- `/add_admin <name>` - Add a new admin candidate
  - Example: `/add_admin Abebe`
  
- `/remove_admin <name>` - Remove an admin candidate
  - Example: `/remove_admin Abebe`
  
- `/list_admins` - List all registered admin candidates

- `/open_voting` - Open voting

- `/close_voting` - Close voting and show winner

- `/reset_votes` - Reset all votes (use with caution!)

- `/dashboard` - Show admin dashboard with statistics

## Bot Flow

1. **Start Screen**: Users see total votes and paginated list of admins
2. **Vote Selection**: Click on an admin to vote
3. **Confirmation**: Vote is recorded, user can view results or change vote
4. **Live Results**: Real-time vote counts with medals for top 3
5. **Voting Closed**: Shows winner when voting is closed

## Database Schema

- `admins` - Stores admin candidates
- `votes` - Stores user votes (one per user)
- `voting_status` - Stores voting open/closed status

## Features for 30+ Admins

- **Pagination**: 6 admins per page with Previous/Next buttons
- **Navigation**: Easy browsing through all candidates
- **Search Ready**: Framework in place for future search functionality

## Notes

- Each user can vote once, but can change their vote
- Votes are stored permanently in PostgreSQL
- Admin commands require user ID to be in `ADMIN_USER_IDS`
- The bot automatically handles duplicate votes

## Troubleshooting

- **Bot not responding**: Check if `BOT_TOKEN` is correct
- **Database errors**: Verify `DATABASE_URL` and ensure PostgreSQL is running
- **Admin commands not working**: Verify your user ID is in `ADMIN_USER_IDS`

To find your Telegram user ID, message [@userinfobot](https://t.me/userinfobot) on Telegram.

