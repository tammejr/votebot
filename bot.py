"""
Telegram Bot for Best Admin of the Year Voting
"""
import os
import sys
import logging
import asyncio
import selectors
from datetime import datetime, timezone
from typing import List, Dict, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)
from telegram.constants import ParseMode
from dotenv import load_dotenv
from database import db

# Fix Windows event loop issue with psycopg
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_USER_IDS = [int(uid.strip()) for uid in os.getenv("ADMIN_USER_IDS", "").split(",") if uid.strip()]

# Pagination constants
ADMINS_PER_PAGE = 6


def is_admin(user_id: int) -> bool:
    """Check if user is a bot admin"""
    return user_id in ADMIN_USER_IDS


def get_medal_emoji(position: int) -> str:
    """Get medal emoji for position"""
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    return medals.get(position, "🎖")


def get_number_emoji(num: int) -> str:
    """Get number emoji for position"""
    emojis = {
        1: "1️⃣", 2: "2️⃣", 3: "3️⃣", 4: "4️⃣", 5: "5️⃣",
        6: "6️⃣", 7: "7️⃣", 8: "8️⃣", 9: "9️⃣", 10: "🔟"
    }
    return emojis.get(num, f"{num}.")


def format_countdown(deadline: datetime) -> str:
    """Format countdown timer"""
    now = datetime.now(timezone.utc)
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    
    if deadline <= now:
        return "⏰ Voting has ended"
    
    diff = deadline - now
    days = diff.days
    hours, remainder = divmod(diff.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    if days > 0:
        return f"⏰ {days}d {hours}h {minutes}m left"
    elif hours > 0:
        return f"⏰ {hours}h {minutes}m left"
    elif minutes > 0:
        return f"⏰ {minutes}m {seconds}s left"
    else:
        return f"⏰ {seconds}s left"


def create_admin_keyboard(admins: List[Dict], page: int = 0) -> InlineKeyboardMarkup:
    """Create paginated inline keyboard for admin selection"""
    keyboard = []
    
    start_idx = page * ADMINS_PER_PAGE
    end_idx = min(start_idx + ADMINS_PER_PAGE, len(admins))
    page_admins = admins[start_idx:end_idx]
    total_pages = (len(admins) + ADMINS_PER_PAGE - 1) // ADMINS_PER_PAGE
    
    # Create buttons in single column with numbers
    for i, admin in enumerate(page_admins, 1):
        num = start_idx + i
        emoji = get_number_emoji(num)
        keyboard.append([InlineKeyboardButton(
            f"{emoji} {admin['name']}",
            callback_data=f"vote_{admin['id']}"
        )])
    
    # Navigation buttons
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⏮️ Previous Page", callback_data=f"page_{page-1}"))
    if end_idx < len(admins):
        nav_buttons.append(InlineKeyboardButton("Next Page ⏭️", callback_data=f"page_{page+1}"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    # Back to menu button
    keyboard.append([InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")])
    
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user_id = update.effective_user.id
    
    # Check if voting is open
    is_open = await db.is_voting_open()
    deadline = await db.get_voting_deadline()
    
    if not is_open:
        winner = await db.get_winner()
        if winner:
            text = f"🚫 Voting Closed\n\n🏆 Winner: {winner['name']}\n🥇 Votes: {winner['vote_count']}\n\nThanks to everyone who voted ❤️"
        else:
            text = "🚫 Voting is currently closed."
        await update.message.reply_text(text)
        return
    
    # Main menu
    total_votes = await db.get_total_votes()
    results = await db.get_vote_results()
    
    text = "⚽ 4-3-3 Troll Football\n"
    text += "━━━━━━━━━━━━━━━━━━━━\n\n"
    text += "🏆 Vote for the BEST TROLLER\n"
    text += "   of the 2025 calendar year\n\n"
    
    # Show countdown
    if deadline:
        countdown = format_countdown(deadline)
        text += f"{countdown}\n\n"
    
    # Show top 3
    if results and len(results) > 0:
        text += "🏅 Current Top 3:\n"
        for idx, result in enumerate(results[:3], 1):
            emoji = get_medal_emoji(idx)
            text += f"{emoji} {result['name']} ({result['vote_count']:,})\n"
        text += "\n"
    
    text += f"📊 Total Votes: {total_votes:,}\n\n"
    text += "Choose an option below 👇"
    
    keyboard = [
        [InlineKeyboardButton("🗳 Vote", callback_data="show_vote")],
        [InlineKeyboardButton("📊 Check Live Votes", callback_data="view_results")]
    ]
    
    # Add My Vote button if user has voted
    user_vote = await db.get_user_vote(user_id)
    if user_vote:
        keyboard.append([InlineKeyboardButton("👤 My Vote", callback_data="my_vote")])
    
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def show_vote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show voting screen"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    
    # Check if voting is open
    is_open = await db.is_voting_open()
    if not is_open:
        await query.edit_message_text("🚫 Voting is currently closed.")
        return
    
    # Get all admins
    admins = await db.list_admins()
    
    if not admins:
        await query.edit_message_text(
            "⚠️ No admin candidates available yet. Please contact an administrator."
        )
        return
    
    total_pages = (len(admins) + ADMINS_PER_PAGE - 1) // ADMINS_PER_PAGE
    total_votes = await db.get_total_votes()
    
    text = "🗳 Vote for Best Troller\n"
    text += "━━━━━━━━━━━━━━━━━━━━\n\n"
    text += f"📄 Page 1 / {total_pages}\n"
    text += f"📊 Total Votes: {total_votes:,}\n\n"
    text += "Select one admin below:\n"
    text += "━━━━━━━━━━━━━━━━━━━━"
    
    keyboard = create_admin_keyboard(admins, page=0)
    await query.edit_message_text(text, reply_markup=keyboard)


async def handle_vote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle vote button click - show confirmation"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    
    # Check if voting is open
    is_open = await db.is_voting_open()
    if not is_open:
        await query.edit_message_text("🚫 Voting is currently closed.")
        return
    
    admin_id = int(query.data.split("_")[1])
    admin = await db.get_admin(admin_id)
    
    if not admin:
        await query.edit_message_text("❌ Admin not found.")
        return
    
    # Check if user already voted for this admin
    user_vote = await db.get_user_vote(user_id)
    if user_vote and user_vote['admin_id'] == admin_id:
        await query.answer("You have already voted for this admin!", show_alert=True)
        return
    
    # Show confirmation preview
    text = "⚠️ Confirm Your Vote\n"
    text += "━━━━━━━━━━━━━━━━━━━━\n\n"
    text += "You are about to vote for:\n\n"
    text += f"🎯 {admin['name']}\n\n"
    
    if user_vote:
        text += f"⚠️ You previously voted for:\n"
        text += f"   {user_vote['admin_name']}\n\n"
        text += "This will change your vote.\n\n"
    
    text += "Are you sure you want to proceed?"
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Confirm Vote", callback_data=f"confirm_vote_{admin_id}"),
            InlineKeyboardButton("❌ Cancel", callback_data="cancel_vote")
        ]
    ]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def confirm_vote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm and cast the vote"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    
    # Check if voting is open
    is_open = await db.is_voting_open()
    if not is_open:
        await query.edit_message_text("🚫 Voting is currently closed.")
        return
    
    admin_id = int(query.data.split("_")[2])
    admin = await db.get_admin(admin_id)
    
    if not admin:
        await query.edit_message_text("❌ Admin not found.")
        return
    
    # Cast vote
    success = await db.cast_vote(user_id, admin_id)
    
    if success:
        # Get updated results to show current vote count
        results = await db.get_vote_results()
        admin_result = next((r for r in results if r['id'] == admin_id), None)
        admin_votes = admin_result['vote_count'] if admin_result else 0
        total_votes = await db.get_total_votes()
        percentage = (admin_votes / total_votes * 100) if total_votes > 0 else 0
        
        text = "✅ Vote Submitted!\n"
        text += "━━━━━━━━━━━━━━━━━━━━\n\n"
        text += f"🎯 You voted for:\n"
        text += f"   {admin['name']}\n\n"
        text += f"📊 Current Stats:\n"
        text += f"   • {admin['name']}: {admin_votes:,} votes ({percentage:.1f}%)\n"
        text += f"   • Total Votes: {total_votes:,}\n\n"
        text += "Thanks for voting 🙌\n"
        text += "Your support has been recorded."
        
        keyboard = [
            [InlineKeyboardButton("📊 Check Live Votes", callback_data="view_results")],
            [InlineKeyboardButton("👤 My Vote", callback_data="my_vote")],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]
        ]
        
        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await query.answer("❌ Failed to record vote. Please try again.", show_alert=True)


async def cancel_vote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel vote and go back to voting screen"""
    query = update.callback_query
    await query.answer()
    
    await show_vote(update, context)


async def handle_page_navigation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle pagination"""
    query = update.callback_query
    await query.answer()
    
    page = int(query.data.split("_")[1])
    admins = await db.list_admins()
    
    if not admins:
        await query.edit_message_text("⚠️ No admin candidates available.")
        return
    
    total_pages = (len(admins) + ADMINS_PER_PAGE - 1) // ADMINS_PER_PAGE
    total_votes = await db.get_total_votes()
    
    text = "🗳 Vote for Best Troller\n"
    text += "━━━━━━━━━━━━━━━━━━━━\n\n"
    text += f"📄 Page {page + 1} / {total_pages}\n"
    text += f"📊 Total Votes: {total_votes:,}\n\n"
    text += "Select one admin below:\n"
    text += "━━━━━━━━━━━━━━━━━━━━"
    
    keyboard = create_admin_keyboard(admins, page=page)
    await query.edit_message_text(text, reply_markup=keyboard)


async def view_results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show live vote results"""
    query = update.callback_query
    await query.answer()
    
    results = await db.get_vote_results()
    total_votes = await db.get_total_votes()
    
    if not results:
        text = "📊 Live Vote Count\n"
        text += "━━━━━━━━━━━━━━━━━━━━\n\n"
        text += "No votes yet. Be the first to vote! 🗳"
        keyboard = [
            [InlineKeyboardButton("🗳 Vote Now", callback_data="show_vote")],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]
        ]
        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    text = "📊 Live Vote Count\n"
    text += "━━━━━━━━━━━━━━━━━━━━\n\n"
    
    # Show top 10 results with visual bars and percentages
    top_result = results[0]['vote_count'] if results else 1
    for idx, result in enumerate(results[:10], 1):
        emoji = get_number_emoji(idx)
        votes = result['vote_count']
        percentage = (votes / total_votes * 100) if total_votes > 0 else 0
        
        # Calculate percentage for visual bar
        bar_percentage = (votes / top_result * 100) if top_result > 0 else 0
        bar_length = int(bar_percentage / 10)  # Scale to 10 characters max
        bar = "█" * bar_length + "░" * (10 - bar_length)
        
        # Add medal for top 3
        if idx <= 3:
            medal = get_medal_emoji(idx)
            text += f"{medal} {emoji} {result['name']}\n"
        else:
            text += f"   {emoji} {result['name']}\n"
        
        text += f"   {bar} {votes:,} votes ({percentage:.1f}%)\n\n"
    
    if len(results) > 10:
        text += f"   ... and {len(results) - 10} more candidates\n\n"
    
    text += "━━━━━━━━━━━━━━━━━━━━\n"
    text += f"🧮 Total Votes: {total_votes:,}"
    
    keyboard = [
        [InlineKeyboardButton("🔄 Refresh", callback_data="view_results")],
        [InlineKeyboardButton("🗳 Vote", callback_data="show_vote")],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]
    ]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def change_vote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Allow user to change their vote"""
    query = update.callback_query
    await query.answer()
    
    is_open = await db.is_voting_open()
    if not is_open:
        await query.edit_message_text("🚫 Voting is currently closed.")
        return
    
    admins = await db.list_admins()
    total_pages = (len(admins) + ADMINS_PER_PAGE - 1) // ADMINS_PER_PAGE
    total_votes = await db.get_total_votes()
    
    text = "🗳 Vote for Best Troller\n"
    text += "━━━━━━━━━━━━━━━━━━━━\n\n"
    text += f"📄 Page 1 / {total_pages}\n"
    text += f"📊 Total Votes: {total_votes:,}\n\n"
    text += "Select one admin below:\n"
    text += "━━━━━━━━━━━━━━━━━━━━"
    
    keyboard = create_admin_keyboard(admins, page=0)
    await query.edit_message_text(text, reply_markup=keyboard)


async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Go back to main menu"""
    query = update.callback_query
    await query.answer()
    
    # Check if voting is open
    is_open = await db.is_voting_open()
    deadline = await db.get_voting_deadline()
    
    if not is_open:
        winner = await db.get_winner()
        if winner:
            text = f"🚫 Voting Closed\n\n🏆 Winner: {winner['name']}\n🥇 Votes: {winner['vote_count']}\n\nThanks to everyone who voted ❤️"
        else:
            text = "🚫 Voting is currently closed."
        await query.edit_message_text(text)
        return
    
    # Main menu
    total_votes = await db.get_total_votes()
    results = await db.get_vote_results()
    user_id = update.effective_user.id
    
    text = "⚽ 4-3-3 Troll Football\n"
    text += "━━━━━━━━━━━━━━━━━━━━\n\n"
    text += "🏆 Vote for the BEST TROLLER\n"
    text += "   of the 2025 calendar year\n\n"
    
    # Show countdown
    if deadline:
        countdown = format_countdown(deadline)
        text += f"{countdown}\n\n"
    
    # Show top 3
    if results and len(results) > 0:
        text += "🏅 Current Top 3:\n"
        for idx, result in enumerate(results[:3], 1):
            emoji = get_medal_emoji(idx)
            text += f"{emoji} {result['name']} ({result['vote_count']:,})\n"
        text += "\n"
    
    text += f"📊 Total Votes: {total_votes:,}\n\n"
    text += "Choose an option below 👇"
    
    keyboard = [
        [InlineKeyboardButton("🗳 Vote", callback_data="show_vote")],
        [InlineKeyboardButton("📊 Check Live Votes", callback_data="view_results")]
    ]
    
    # Add My Vote button if user has voted
    user_vote = await db.get_user_vote(user_id)
    if user_vote:
        keyboard.append([InlineKeyboardButton("👤 My Vote", callback_data="my_vote")])
    
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def my_vote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user's vote information"""
    user_id = update.effective_user.id
    
    user_vote = await db.get_user_vote(user_id)
    
    if not user_vote:
        text = "👤 My Vote\n"
        text += "━━━━━━━━━━━━━━━━━━━━\n\n"
        text += "❌ You haven't voted yet.\n\n"
        text += "🗳 Cast your vote now!"
        
        keyboard = [
            [InlineKeyboardButton("🗳 Vote Now", callback_data="show_vote")],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]
        ]
    else:
        # Get current stats for the voted admin
        results = await db.get_vote_results()
        admin_result = next((r for r in results if r['id'] == user_vote['admin_id']), None)
        admin_votes = admin_result['vote_count'] if admin_result else 0
        total_votes = await db.get_total_votes()
        percentage = (admin_votes / total_votes * 100) if total_votes > 0 else 0
        
        # Format vote date
        voted_at = user_vote['voted_at']
        if isinstance(voted_at, str):
            try:
                voted_at = datetime.fromisoformat(voted_at.replace('Z', '+00:00'))
            except:
                voted_at = datetime.now()
        elif not isinstance(voted_at, datetime):
            voted_at = datetime.now()
        
        vote_date = voted_at.strftime("%B %d, %Y at %H:%M")
        
        text = "👤 My Vote\n"
        text += "━━━━━━━━━━━━━━━━━━━━\n\n"
        text += f"🎯 You voted for:\n"
        text += f"   {user_vote['admin_name']}\n\n"
        text += f"📅 Voted on:\n"
        text += f"   {vote_date}\n\n"
        text += f"📊 Current Stats:\n"
        text += f"   • {user_vote['admin_name']}: {admin_votes:,} votes ({percentage:.1f}%)\n"
        text += f"   • Total Votes: {total_votes:,}\n\n"
        text += "You can change your vote anytime!"
        
        keyboard = [
            [InlineKeyboardButton("🔄 Change Vote", callback_data="show_vote")],
            [InlineKeyboardButton("📊 Check Live Votes", callback_data="view_results")],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")]
        ]
    
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def close_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Close the message"""
    query = update.callback_query
    await query.answer()
    await query.delete_message()


async def search_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle search admins callback"""
    query = update.callback_query
    await query.answer("🔍 Search feature coming soon! Use pagination to browse all admins.", show_alert=True)


# Admin Commands
async def add_admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add an admin candidate"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    if not context.args or len(context.args) < 1:
        await update.message.reply_text(
            "Usage: /add_admin <name>\n"
            "Example: /add_admin Abebe"
        )
        return
    
    name = " ".join(context.args)
    
    try:
        admin_id = await db.add_admin(name, None)
        await update.message.reply_text(
            f"✅ Admin '{name}' added successfully! (ID: {admin_id})"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")


async def remove_admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove an admin candidate"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    if not context.args or len(context.args) < 1:
        await update.message.reply_text("Usage: /remove_admin <name>")
        return
    
    name = " ".join(context.args)
    success = await db.remove_admin(name)
    
    if success:
        await update.message.reply_text(f"✅ Admin '{name}' removed successfully!")
    else:
        await update.message.reply_text(f"❌ Admin '{name}' not found.")


async def list_admins_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all admin candidates"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    admins = await db.list_admins()
    
    if not admins:
        await update.message.reply_text("📋 No admin candidates registered yet.")
        return
    
    text = "📋 Admin Candidates:\n\n"
    for idx, admin in enumerate(admins, 1):
        text += f"{idx}. {admin['name']} (ID: {admin['id']})\n"
    
    text += f"\nTotal: {len(admins)} admins"
    
    await update.message.reply_text(text)


async def open_voting_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Open voting"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    await db.set_voting_status(True)
    await update.message.reply_text("✅ Voting is now OPEN!")


async def close_voting_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Close voting"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    await db.set_voting_status(False)
    winner = await db.get_winner()
    
    if winner:
        text = f"🚫 Voting Closed\n\n🏆 Winner: {winner['name']}\n🥇 Votes: {winner['vote_count']}\n\nThanks to everyone who voted ❤️"
    else:
        text = "🚫 Voting is now CLOSED!"
    
    await update.message.reply_text(text)


async def reset_votes_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reset all votes"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    await db.reset_votes()
    await update.message.reply_text("✅ All votes have been reset!")


async def admin_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show admin dashboard"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    total_votes = await db.get_total_votes()
    is_open = await db.is_voting_open()
    winner = await db.get_winner()
    
    text = "🔐 Admin Dashboard\n\n"
    text += f"• Total Votes: {total_votes:,}\n"
    text += f"• Voting Status: {'🟢 OPEN' if is_open else '🔴 CLOSED'}\n"
    
    if winner:
        text += f"• Leading Admin: {winner['name']} ({winner['vote_count']} votes)\n"
    else:
        text += "• Leading Admin: None\n"
    
    keyboard = [
        [
            InlineKeyboardButton("🔒 Close Voting" if is_open else "🟢 Open Voting", 
                               callback_data="toggle_voting"),
            InlineKeyboardButton("📥 Export Results", callback_data="export_results")
        ],
        [InlineKeyboardButton("🔄 Reset Votes", callback_data="confirm_reset")],
        [InlineKeyboardButton("❌ Close", callback_data="close")]
    ]
    
    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def toggle_voting(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Toggle voting status"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.answer("❌ Permission denied", show_alert=True)
        return
    
    is_open = await db.is_voting_open()
    await db.set_voting_status(not is_open)
    
    if not is_open:
        winner = await db.get_winner()
        if winner:
            text = f"🚫 Voting Closed\n\n🏆 Winner: {winner['name']}\n🥇 Votes: {winner['vote_count']}\n\nThanks to everyone who voted ❤️"
        else:
            text = "🚫 Voting is now CLOSED!"
    else:
        text = "✅ Voting is now OPEN!"
    
    await query.edit_message_text(text)


async def confirm_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm reset votes"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.answer("❌ Permission denied", show_alert=True)
        return
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Yes, Reset", callback_data="do_reset"),
            InlineKeyboardButton("❌ Cancel", callback_data="admin_dashboard")
        ]
    ]
    
    await query.edit_message_text(
        "⚠️ Are you sure you want to reset ALL votes?\n\nThis action cannot be undone!",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def do_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Perform reset"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.answer("❌ Permission denied", show_alert=True)
        return
    
    await db.reset_votes()
    await query.edit_message_text("✅ All votes have been reset!")


async def export_results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Export vote results"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.answer("❌ Permission denied", show_alert=True)
        return
    
    results = await db.get_vote_results()
    total_votes = await db.get_total_votes()
    
    if not results:
        await query.answer("No votes to export", show_alert=True)
        return
    
    # Format as CSV-like text
    text = "📥 Vote Results Export\n\n"
    text += "Rank,Admin Name,Username,Votes\n"
    text += "─" * 50 + "\n"
    
    for idx, result in enumerate(results, 1):
        username = result.get('username', '') or ''
        text += f"{idx},{result['name']},{username},{result['vote_count']}\n"
    
    text += f"\nTotal Votes: {total_votes:,}\n"
    text += f"Total Candidates: {len(results)}"
    
    # Telegram has a message limit, so we might need to split
    if len(text) > 4000:
        # Send as multiple messages
        parts = text.split('\n')
        current_text = "📥 Vote Results Export\n\n"
        for part in parts:
            if len(current_text + part + '\n') > 4000:
                await query.message.reply_text(current_text)
                current_text = part + '\n'
            else:
                current_text += part + '\n'
        if current_text.strip():
            await query.message.reply_text(current_text)
        await query.answer("Results exported above", show_alert=True)
    else:
        await query.message.reply_text(text)
        await query.answer("Results exported", show_alert=True)


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all callback queries"""
    query = update.callback_query
    data = query.data
    
    if data.startswith("confirm_vote_"):
        await confirm_vote(update, context)
    elif data.startswith("vote_"):
        await handle_vote(update, context)
    elif data.startswith("page_"):
        await handle_page_navigation(update, context)
    elif data == "view_results":
        await view_results(update, context)
    elif data == "show_vote":
        await show_vote(update, context)
    elif data == "change_vote":
        await change_vote(update, context)
    elif data == "back_to_menu":
        await back_to_menu(update, context)
    elif data == "my_vote":
        await my_vote(update, context)
    elif data == "cancel_vote":
        await cancel_vote(update, context)
    elif data == "close":
        await close_message(update, context)
    elif data == "search_admins":
        await search_admins(update, context)
    elif data == "toggle_voting":
        await toggle_voting(update, context)
    elif data == "confirm_reset":
        await confirm_reset(update, context)
    elif data == "do_reset":
        await do_reset(update, context)
    elif data == "export_results":
        await export_results(update, context)
    elif data == "admin_dashboard":
        # Re-show dashboard
        total_votes = await db.get_total_votes()
        is_open = await db.is_voting_open()
        winner = await db.get_winner()
        
        text = "🔐 Admin Dashboard\n\n"
        text += f"• Total Votes: {total_votes:,}\n"
        text += f"• Voting Status: {'🟢 OPEN' if is_open else '🔴 CLOSED'}\n"
        
        if winner:
            text += f"• Leading Admin: {winner['name']} ({winner['vote_count']} votes)\n"
        else:
            text += "• Leading Admin: None\n"
        
        keyboard = [
            [
                InlineKeyboardButton("🔒 Close Voting" if is_open else "🟢 Open Voting", 
                                   callback_data="toggle_voting"),
                InlineKeyboardButton("📥 Export Results", callback_data="export_results")
            ],
            [InlineKeyboardButton("🔄 Reset Votes", callback_data="confirm_reset")],
            [InlineKeyboardButton("❌ Close", callback_data="close")]
        ]
        
        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def post_init(application: Application):
    """Initialize database after bot starts"""
    await db.connect()
    await db.init_db()
    logger.info("Database initialized")


async def post_shutdown(application: Application):
    """Cleanup on bot shutdown"""
    await db.close()
    logger.info("Database connection closed")


def main():
    """Start the bot"""
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN not found in environment variables!")
        return
    
    application = Application.builder().token(BOT_TOKEN).post_init(post_init).post_shutdown(post_shutdown).build()
    
    # Command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("myvote", my_vote))
    application.add_handler(CommandHandler("add_admin", add_admin_cmd))
    application.add_handler(CommandHandler("remove_admin", remove_admin_cmd))
    application.add_handler(CommandHandler("list_admins", list_admins_cmd))
    application.add_handler(CommandHandler("open_voting", open_voting_cmd))
    application.add_handler(CommandHandler("close_voting", close_voting_cmd))
    application.add_handler(CommandHandler("reset_votes", reset_votes_cmd))
    application.add_handler(CommandHandler("dashboard", admin_dashboard))
    
    # Callback query handler
    application.add_handler(CallbackQueryHandler(callback_handler))
    
    logger.info("Bot starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

