import os
from dotenv import load_dotenv

from telegram import BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters
)
from telegram.request import HTTPXRequest

from database.db import create_tables

from handlers.start import start

from handlers.subjects import (
    add_subject_handler,
    list_subjects_handler,
    delete_subject_handler
)

from handlers.pdf_handler import (
    pdf_handler,
    pdf_subject_handler,
    summarize_pdf_handler,
    ask_pdf_handler
)

from handlers.quiz_handler import (
    quiz_handler,
    quiz_answer_handler,
    quiz_cancel_handler
)


load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

# آدرس پروکسی VPN (اگه نخوای، توی .env چیزی ننویس)
PROXY = os.getenv("PROXY", "")


async def set_commands(app):
    """معرفی دستورها به تلگرام برای دکمه‌ی Menu کنار کادر نوشتن"""
    await app.bot.set_my_commands([
        BotCommand("start", "شروع ربات"),
        BotCommand("add_subject", "اضافه کردن درس"),
        BotCommand("list_subjects", "لیست درس‌ها"),
        BotCommand("delete_subject", "حذف درس"),
        BotCommand("pdf_subject", "انتخاب درس برای PDF"),
        BotCommand("summarize", "خلاصه‌سازی PDF"),
        BotCommand("ask", "پرسیدن سؤال از جزوه"),
        BotCommand("quiz", "شروع آزمون"),
        BotCommand("quiz_cancel", "لغو آزمون"),
    ])


def main():
    if not BOT_TOKEN:
        print("ERROR: BOT_TOKEN در فایل .env پیدا نشد.")
        return

    # ساخت جدول‌های دیتابیس
    create_tables()

    # ساخت ربات (با پروکسی اگه گذاشته باشی)
    builder = Application.builder().token(BOT_TOKEN)

    if PROXY:
        request = HTTPXRequest(
            proxy=PROXY,
            connect_timeout=30,
            read_timeout=30
        )
        updates_request = HTTPXRequest(
            proxy=PROXY,
            connect_timeout=30,
            read_timeout=30
        )
        builder = builder.request(request).get_updates_request(updates_request)
    else:
        builder = builder.connect_timeout(30).read_timeout(30)

    # post_init: بعد از روشن شدن ربات، دستورها به تلگرام معرفی می‌شن
    # concurrent_updates: وقتی ربات داره خلاصه می‌سازه، به بقیه‌ی پیام‌ها هم جواب بده
    app = (
        builder
        .post_init(set_commands)
        .concurrent_updates(True)
        .build()
    )

    # دستورات اصلی
    app.add_handler(CommandHandler("start", start))

    # مدیریت درس‌ها
    app.add_handler(CommandHandler("add_subject", add_subject_handler))
    app.add_handler(CommandHandler("list_subjects", list_subjects_handler))
    app.add_handler(CommandHandler("subjects", list_subjects_handler))
    app.add_handler(CommandHandler("delete_subject", delete_subject_handler))

    # مدیریت PDF
    app.add_handler(CommandHandler("pdf_subject", pdf_subject_handler))
    app.add_handler(CommandHandler("summarize", summarize_pdf_handler))
    app.add_handler(CommandHandler("ask", ask_pdf_handler))

    # آزمون هوشمند
    app.add_handler(CommandHandler("quiz", quiz_handler))
    app.add_handler(CommandHandler("quiz_cancel", quiz_cancel_handler))

    # دریافت فایل PDF
    app.add_handler(
        MessageHandler(
            filters.Document.PDF,
            pdf_handler
        )
    )

    # دریافت جواب سؤال‌های آزمون
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            quiz_answer_handler
        )
    )

    print("AI Study Assistant is running...")

    app.run_polling()


if __name__ == "__main__":
    main()