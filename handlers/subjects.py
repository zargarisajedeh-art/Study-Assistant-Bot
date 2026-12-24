from telegram import Update
from telegram.ext import ContextTypes
from database.subjects import add_subject, get_subjects, delete_subject


async def add_subject_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_user.id

    if not context.args:
        await update.message.reply_text("مثال: /add_subject ریاضی")
        return

    subject_name = " ".join(context.args)

    # جلوگیری از ثبت درس تکراری
    if any(s["subject_name"] == subject_name for s in get_subjects(telegram_id)):
        await update.message.reply_text("این درس قبلاً اضافه شده.")
        return

    add_subject(telegram_id, subject_name)

    await update.message.reply_text(f"درس «{subject_name}» اضافه شد! 📚")


async def list_subjects_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        telegram_id = update.effective_user.id
        subjects = get_subjects(telegram_id)

        if not subjects:
            await update.message.reply_text(
                "📚 هنوز درسی اضافه نکردی.\n"
                "برای افزودن درس بنویس:\n"
                "/add_subject ریاضی"
            )
            return

        message = "📚 فهرست درس‌های تو:\n\n"

        # شماره‌ی نمایشی از ۱ شروع می‌شه
        for number, subject in enumerate(subjects, start=1):
            message += (
                f"🔹 شماره: {number}\n"
                f"📖 نام درس: {subject['subject_name']}\n\n"
            )

        message += "برای حذف یک درس بنویس:\n/delete_subject شماره"

        await update.message.reply_text(message)

    except Exception as error:
        print("LIST SUBJECTS ERROR:", repr(error))
        await update.message.reply_text(f"خطا در نمایش لیست: {error}")


async def delete_subject_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("مثال: /delete_subject 1")
        return

    try:
        display_number = int(context.args[0])
        telegram_id = update.effective_user.id
        subjects = get_subjects(telegram_id)

        # شماره‌ی نمایشی باید بین ۱ تا تعداد درس‌ها باشه
        if display_number < 1 or display_number > len(subjects):
            await update.message.reply_text("این درس پیدا نشد.")
            return

        # پیدا کردن شماره‌ی واقعی (id) درس تو دیتابیس
        real_id = subjects[display_number - 1]["id"]
        deleted = delete_subject(telegram_id, real_id)

        if deleted:
            await update.message.reply_text("درس حذف شد! 🗑️")
        else:
            await update.message.reply_text("این درس پیدا نشد.")

    except ValueError:
        await update.message.reply_text("شماره درس باید عدد باشد.")
    except Exception as error:
        print("DELETE SUBJECT ERROR:", repr(error))
        await update.message.reply_text(f"خطا در حذف درس: {error}")
