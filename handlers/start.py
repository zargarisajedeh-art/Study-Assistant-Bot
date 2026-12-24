from telegram import Update
from telegram.ext import ContextTypes

from database.users import add_user


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    add_user(user.id, user.username)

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
