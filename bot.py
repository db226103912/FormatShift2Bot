import os
import io
import asyncio
from datetime import datetime
from PIL import Image
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

# ==================== CONFIGURATION ====================
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable not set!")

# Supported formats
SUPPORTED_FORMATS = {
    "PNG": "png",
    "JPG": "jpg",
    "WEBP": "webp",
    "BMP": "bmp",
    "GIF": "gif"
}

# ==================== KEYBOARD FUNCTIONS ====================
def get_main_keyboard():
    keyboard = [
        [InlineKeyboardButton("🔄 Convert Image", callback_data="convert")],
        [InlineKeyboardButton("📐 Resize Image", callback_data="resize")],
        [InlineKeyboardButton("📊 Info", callback_data="info")],
        [InlineKeyboardButton("ℹ️ Help", callback_data="help")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_format_keyboard():
    keyboard = [
        [InlineKeyboardButton("📷 PNG", callback_data="format_png"),
         InlineKeyboardButton("🖼️ JPG", callback_data="format_jpg")],
        [InlineKeyboardButton("🌐 WEBP", callback_data="format_webp"),
         InlineKeyboardButton("🖨️ BMP", callback_data="format_bmp")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="back")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_size_keyboard():
    keyboard = [
        [InlineKeyboardButton("🔲 512x512", callback_data="size_512"),
         InlineKeyboardButton("🔳 768x768", callback_data="size_768")],
        [InlineKeyboardButton("⬜ 1024x1024", callback_data="size_1024")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="back")]
    ]
    return InlineKeyboardMarkup(keyboard)

# ==================== COMMAND HANDLERS ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    welcome_message = (
        f"✨ Welcome {user.first_name} to **FormatShiftBot**!\n\n"
        "🔄 I can convert and resize your images for FREE!\n\n"
        "**What I can do:**\n"
        "• Convert PNG ↔ JPG ↔ WEBP ↔ BMP\n"
        "• Resize images to any dimensions\n"
        "• Keep original quality\n\n"
        "📤 Just send me an image or use the buttons below!"
    )
    await update.message.reply_text(
        welcome_message,
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    help_text = (
        "📖 **FormatShiftBot User Guide**\n\n"
        "**🔄 Convert Image**\n"
        "• Click 'Convert Image'\n"
        "• Send an image\n"
        "• Choose output format\n\n"
        "**📐 Resize Image**\n"
        "• Click 'Resize Image'\n"
        "• Send an image\n"
        "• Choose new size\n\n"
        "**Supported Formats**\n"
        "• PNG, JPG, WEBP, BMP, GIF\n\n"
        "**Commands**\n"
        "/start - Start the bot\n"
        "/help - Show this help"
    )
    await update.message.reply_text(
        help_text,
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

# ==================== CALLBACK HANDLERS ====================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline button presses"""
    query = update.callback_query
    await query.answer()

    data = query.data

    if data == "convert":
        await query.edit_message_text(
            "🔄 **Send me an image**\n\n"
            "Then choose the output format:",
            parse_mode="Markdown",
            reply_markup=get_format_keyboard()
        )
        context.user_data["action"] = "convert"

    elif data == "resize":
        await query.edit_message_text(
            "📐 **Send me an image**\n\n"
            "Then choose the new size:",
            parse_mode="Markdown",
            reply_markup=get_size_keyboard()
        )
        context.user_data["action"] = "resize"

    elif data.startswith("format_"):
        format_map = {
            "format_png": "PNG",
            "format_jpg": "JPG",
            "format_webp": "WEBP",
            "format_bmp": "BMP"
        }
        context.user_data["format"] = format_map.get(data, "PNG")
        context.user_data["action"] = "convert_ready"

        await query.edit_message_text(
            f"✅ Format set to **{context.user_data['format']}**\n\n"
            "Now send me an image to convert! 📸",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

    elif data.startswith("size_"):
        size_map = {
            "size_512": "512x512",
            "size_768": "768x768",
            "size_1024": "1024x1024"
        }
        context.user_data["size"] = size_map.get(data, "512x512")
        context.user_data["action"] = "resize_ready"

        await query.edit_message_text(
            f"✅ Size set to **{context.user_data['size']}**\n\n"
            "Now send me an image to resize! 📸",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

    elif data == "info":
        info_text = (
            "🤖 **FormatShiftBot**\n\n"
            "Version: 1.0.0\n"
            "Built with python-telegram-bot v21.10\n"
            "Hosted on Railway\n\n"
            "🔧 **Supported Formats:**\n"
            "• PNG, JPG, WEBP, BMP, GIF"
        )
        await query.edit_message_text(
            info_text,
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

    elif data == "help":
        await help_command(update, context)

    elif data == "back":
        await query.edit_message_text(
            "🏠 **Main Menu**",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )
        context.user_data["action"] = None

# ==================== IMAGE PROCESSING ====================
async def convert_image(image_data: bytes, target_format: str):
    """Convert image to different format"""
    try:
        img = Image.open(io.BytesIO(image_data))

        # Handle RGBA to RGB conversion for JPG
        if target_format.upper() == 'JPG' and img.mode == 'RGBA':
            background = Image.new('RGB', img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[3])
            img = background
        elif target_format.upper() == 'JPG':
            img = img.convert('RGB')

        output = io.BytesIO()
        format_type = 'JPEG' if target_format.upper() == 'JPG' else target_format.upper()
        img.save(output, format=format_type)
        output.seek(0)

        return output.read()
    except Exception as e:
        print(f"Conversion error: {e}")
        return None

async def resize_image(image_data: bytes, target_size: str):
    """Resize image to target size"""
    try:
        width, height = map(int, target_size.split("x"))
        img = Image.open(io.BytesIO(image_data))

        # Convert RGBA to RGB for JPG
        if img.mode == 'RGBA':
            background = Image.new('RGB', img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[3])
            img = background

        img_resized = img.resize((width, height), Image.Resampling.LANCZOS)

        output = io.BytesIO()
        img_resized.save(output, format='PNG')
        output.seek(0)

        return output.read()
    except Exception as e:
        print(f"Resize error: {e}")
        return None

# ==================== MESSAGE HANDLERS ====================
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle text messages"""
    action = context.user_data.get("action", "")

    if action in ["convert", "convert_ready"]:
        await update.message.reply_text(
            "📸 **Please send an image file**\n\n"
            "I need an actual image to convert.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

    elif action in ["resize", "resize_ready"]:
        await update.message.reply_text(
            "📸 **Please send an image file**\n\n"
            "I need an actual image to resize.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

    else:
        await update.message.reply_text(
            "👋 **Send me an image or use the buttons below!**",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle image messages"""
    action = context.user_data.get("action", "")

    try:
        photo = await update.message.photo[-1].get_file()
        image_data = await photo.download_as_bytearray()

        if action == "convert" or action == "convert_ready":
            target_format = context.user_data.get("format", "PNG")

            await update.message.reply_text(
                f"🔄 **Converting to {target_format}...**",
                parse_mode="Markdown"
            )

            converted = await convert_image(image_data, target_format)

            if converted:
                await update.message.reply_document(
                    document=io.BytesIO(converted),
                    filename=f"converted.{target_format.lower()}",
                    caption=f"✅ **Converted to {target_format}**",
                    parse_mode="Markdown",
                    reply_markup=get_main_keyboard()
                )
            else:
                await update.message.reply_text(
                    "❌ **Conversion failed**\n\n"
                    "Please try a different image or format.",
                    parse_mode="Markdown",
                    reply_markup=get_main_keyboard()
                )

        elif action == "resize" or action == "resize_ready":
            target_size = context.user_data.get("size", "512x512")

            await update.message.reply_text(
                f"📐 **Resizing to {target_size}...**",
                parse_mode="Markdown"
            )

            resized = await resize_image(image_data, target_size)

            if resized:
                await update.message.reply_document(
                    document=io.BytesIO(resized),
                    filename=f"resized_{target_size.replace('x', 'X')}.png",
                    caption=f"✅ **Resized to {target_size}**",
                    parse_mode="Markdown",
                    reply_markup=get_main_keyboard()
                )
            else:
                await update.message.reply_text(
                    "❌ **Resize failed**\n\n"
                    "Please try a different image or size.",
                    parse_mode="Markdown",
                    reply_markup=get_main_keyboard()
                )

        else:
            await update.message.reply_text(
                "🖼️ **Image received!**\n\n"
                "Use the buttons below to convert or resize it.",
                parse_mode="Markdown",
                reply_markup=get_format_keyboard()
            )

    except Exception as e:
        print(f"Image handling error: {e}")
        await update.message.reply_text(
            "❌ **Error processing image**\n\n"
            "Please try again with a different image.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

# ==================== MAIN FUNCTION ====================
def main():
    """Start the bot"""
    print("🚀 Starting FormatShiftBot...")
    print(f"📋 Supported formats: {', '.join(SUPPORTED_FORMATS.keys())}")

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .connect_timeout(30.0)
        .read_timeout(30.0)
        .build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))

    application.add_handler(CallbackQueryHandler(button_handler))

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    application.add_handler(MessageHandler(filters.PHOTO, handle_image))

    print("✅ Bot is running! Press Ctrl+C to stop.")
    application.run_polling()

if __name__ == "__main__":
    main()
