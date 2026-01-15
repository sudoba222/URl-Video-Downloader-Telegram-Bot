"""
Simple Telegram Video Downloader Bot
Downloads videos from social media with quality selection
"""

import os
import logging
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
import yt_dlp

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Get bot token
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Create downloads folder
os.makedirs('downloads', exist_ok=True)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Welcome message with beautiful formatting"""
    welcome_text = (
        "🎬 <b>Video Downloader Bot</b> 🎬\n\n"
        "✨ Send me any video URL and I'll download it for you!\n\n"
        "📌 <b>Supported Platforms:</b>\n"
        "   • Instagram 📷\n"
        "   • TikTok 🎵\n"
        "   • YouTube ▶️\n"
        "   • Twitter/X 🐦\n"
        "   • Facebook 👍\n"
        "   • And 1000+ more!\n\n"
        "🎯 <b>How to use:</b>\n"
        "   1. Send me a video URL\n"
        "   2. Choose your quality\n"
        "   3. Get your video!\n\n"
        "💡 Type /help for more info"
    )
    await update.message.reply_text(welcome_text, parse_mode='HTML')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help message"""
    help_text = (
        "📖 <b>How to Use</b>\n\n"
        "1️⃣ Copy a video URL from any platform\n"
        "2️⃣ Send it to me\n"
        "3️⃣ Choose quality (High/Medium/Low)\n"
        "4️⃣ Receive your video!\n\n"
        "⚠️ <b>Limits:</b>\n"
        "   • Max file size: 50MB\n"
        "   • Public videos only\n\n"
        "❓ Issues? Make sure the URL is public and try again!"
    )
    await update.message.reply_text(help_text, parse_mode='HTML')


async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle video URL and show quality options"""
    url = update.message.text.strip()
    
    # Check if it's a URL
    if not url.startswith(('http://', 'https://')):
        await update.message.reply_text(
            "❌ Please send a valid URL\n\n"
            "Example: https://www.instagram.com/p/xxxxx/"
        )
        return
    
    # Save URL for later use
    context.user_data['video_url'] = url
    
    # Create quality selection buttons
    keyboard = [
        [
            InlineKeyboardButton("🌟 High Quality", callback_data="quality_high"),
            InlineKeyboardButton("⚡ Medium Quality", callback_data="quality_medium"),
        ],
        [
            InlineKeyboardButton("📱 Low Quality (Faster)", callback_data="quality_low"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "🎯 <b>Choose Video Quality:</b>\n\n"
        "🌟 High - Best quality (may be large)\n"
        "⚡ Medium - Balanced quality and size\n"
        "📱 Low - Smaller file, faster download",
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def handle_quality_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle quality button press and download video"""
    query = update.callback_query
    await query.answer()
    
    # Get the selected quality
    quality = query.data.split('_')[1]  # Extract 'high', 'medium', or 'low'
    url = context.user_data.get('video_url')
    
    if not url:
        await query.edit_message_text("❌ Error: URL not found. Please send the URL again.")
        return
    
    # Show downloading message
    await query.edit_message_text(
        f"⏳ <b>Downloading...</b>\n\n"
        f"Quality: {quality.capitalize()}\n"
        f"Please wait...",
        parse_mode='HTML'
    )
    
    try:
        # Set quality options
        if quality == 'high':
            format_option = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
        elif quality == 'medium':
            format_option = 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best'
        else:  # low
            format_option = 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/best'
        
        # Download settings
        ydl_opts = {
            'format': format_option,
            'outtmpl': 'downloads/%(id)s.%(ext)s',
            'quiet': True,
            'no_warnings': True,
        }
        
        # Download video
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            video_file = ydl.prepare_filename(info)
            video_title = info.get('title', 'Video')
        
        # Check file size
        file_size = os.path.getsize(video_file) / (1024 * 1024)  # Convert to MB
        
        if file_size > 50:
            os.remove(video_file)
            await query.edit_message_text(
                f"❌ <b>File too large!</b>\n\n"
                f"Size: {file_size:.1f}MB\n"
                f"Telegram limit: 50MB\n\n"
                f"💡 Try a lower quality option!",
                parse_mode='HTML'
            )
            return
        
        # Update status
        await query.edit_message_text(
            f"📤 <b>Uploading...</b>\n\n"
            f"Quality: {quality.capitalize()}\n"
            f"Size: {file_size:.1f}MB",
            parse_mode='HTML'
        )
        
        # Send video
        with open(video_file, 'rb') as video:
            await context.bot.send_video(
                chat_id=query.message.chat_id,
                video=video,
                caption=f"✅ <b>{video_title}</b>\n\nQuality: {quality.capitalize()}",
                supports_streaming=True,
                parse_mode='HTML'
            )
        
        # Delete messages
        await query.message.delete()
        
        # Clean up file
        os.remove(video_file)
        logger.info(f"Video sent successfully: {video_title}")
        
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        await query.edit_message_text(
            "❌ <b>Download failed!</b>\n\n"
            "Possible reasons:\n"
            "   • Video is private\n"
            "   • Invalid URL\n"
            "   • Platform blocked\n\n"
            "Please try another video!",
            parse_mode='HTML'
        )
        # Clean up any files
        for file in os.listdir('downloads'):
            try:
                os.remove(os.path.join('downloads', file))
            except:
                pass


def main():
    """Start the bot"""
    print("🤖 Starting bot...")
    
    # Create application
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))
    app.add_handler(CallbackQueryHandler(handle_quality_selection))
    
    # Start bot
    print("✅ Bot is running!")
    print("Press Ctrl+C to stop")
    app.run_polling()


if __name__ == '__main__':
    main()
