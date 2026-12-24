from telegram import Update
from telegram.ext import ContextTypes


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = (
        "سلام! 🌱\n"
        "به دستیار هوشمند مطالعه خوش اومدی.\n\n"
        "من می‌تونم بهت کمک کنم:\n"
        "📚 مدیریت درس‌ها\n"
        "📄 دریافت و خلاصه‌سازی PDF\n"
        "🤖 کمک هوش مصنوعی در مطالعه\n\n"
        "برای شروع از دستور /add_subject استفاده کن."
    )

    await update.message.reply_text(message)