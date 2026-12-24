import os
import re
import uuid
import traceback
import asyncio

from telegram import Update
from telegram.ext import ContextTypes

from database.subjects import get_subjects
from database.pdfs import add_pdf, get_pdfs
from services.pdf_service import extract_text_from_pdf, get_pdf_info
from services.ai_service import summarize_text, ask_ai


FILES_DIR = "files"


def split_message(text, limit=4000):
    return [text[i:i + limit] for i in range(0, len(text), limit)]


def find_relevant_text(text, question, max_chars=4000, chunk_size=1000):
    """
    متن را به تکه‌های کوچک تقسیم می‌کند و تکه‌هایی را که بیشترین
    اشتراک کلمه با سؤال دارند برمی‌گرداند.
    """
    if len(text) <= max_chars:
        return text

    chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]
    words = set(re.findall(r"\w{3,}", question))

    scored = []
    for index, chunk in enumerate(chunks):
        score = sum(1 for word in words if word in chunk)
        scored.append((score, index))

    scored.sort(key=lambda item: (-item[0], item[1]))
    top = sorted(index for _, index in scored[: max_chars // chunk_size])

    return "\n...\n".join(chunks[i] for i in top)


async def pdf_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_user.id
    document = update.message.document

    if not document.file_name.lower().endswith(".pdf"):
        await update.message.reply_text("لطفاً فقط فایل PDF ارسال کن.")
        return

    subjects = get_subjects(telegram_id)

    if not subjects:
        await update.message.reply_text("اول باید یک درس اضافه کنی.")
        return

    subject_id = context.user_data.get("pdf_subject_id")

    if not subject_id:
        message = "این PDF مربوط به کدام درس است؟\n\n"

        # شماره‌ی نمایشی از ۱ شروع می‌شه
        for number, subject in enumerate(subjects, start=1):
            message += f"{number} - {subject['subject_name']}\n"

        message += "\nشماره درس را با دستور زیر بفرست:\n/pdf_subject شماره"
        await update.message.reply_text(message)
        return

    valid_subject_ids = [subject["id"] for subject in subjects]

    if subject_id not in valid_subject_ids:
        context.user_data.pop("pdf_subject_id", None)
        await update.message.reply_text("درس انتخاب‌شده معتبر نیست.")
        return

    os.makedirs(FILES_DIR, exist_ok=True)
    file_path = os.path.join(FILES_DIR, f"{uuid.uuid4().hex}.pdf")

    try:
        telegram_file = await document.get_file()
        await telegram_file.download_to_drive(file_path)

        text = extract_text_from_pdf(file_path)
        info = get_pdf_info(file_path)

        add_pdf(
            telegram_id,
            subject_id,
            document.file_name,
            file_path
        )

        context.user_data["last_pdf_subject_id"] = subject_id
        context.user_data.pop("pdf_subject_id", None)

        if not text.strip():
            result = "فایل دریافت شد، اما متن قابل استخراجی نداشت."
        else:
            result = (
                f"PDF با موفقیت دریافت شد! 📚\n"
                f"نام فایل: {document.file_name}\n"
                f"تعداد صفحات: {info['page_count']}\n"
                f"تعداد کاراکترها: {len(text)}\n\n"
                f"برای خلاصه‌سازی دستور /summarize را بفرست.\n"
                f"برای سؤال پرسیدن دستور /ask را بفرست."
            )

        await update.message.reply_text(result)

    except Exception:
        traceback.print_exc()

        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

        await update.message.reply_text(
            "در پردازش PDF مشکلی پیش آمد. جزئیات خطا در ترمینال ثبت شد."
        )


async def pdf_subject_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "شماره درس را وارد کن.\nمثال:\n/pdf_subject 2"
        )
        return

    try:
        display_number = int(context.args[0])
    except ValueError:
        await update.message.reply_text("شماره درس باید عدد باشد.")
        return

    telegram_id = update.effective_user.id
    subjects = get_subjects(telegram_id)

    # شماره‌ی نمایشی باید بین ۱ تا تعداد درس‌ها باشه
    if display_number < 1 or display_number > len(subjects):
        await update.message.reply_text("این شماره درس وجود ندارد.")
        return

    # پیدا کردن شماره‌ی واقعی (id) درس تو دیتابیس
    subject = subjects[display_number - 1]
    context.user_data["pdf_subject_id"] = subject["id"]

    await update.message.reply_text(
        f"درس «{subject['subject_name']}» انتخاب شد. حالا فایل PDF را ارسال کن."
    )


async def summarize_pdf_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_user.id
    subject_id = context.user_data.get("last_pdf_subject_id")

    if not subject_id:
        await update.message.reply_text(
            "اول یک PDF انتخاب و ارسال کن."
        )
        return

    pdfs = get_pdfs(telegram_id, subject_id)

    if not pdfs:
        await update.message.reply_text("برای این درس PDF پیدا نشد.")
        return

    pdf = pdfs[-1]
    file_path = pdf["file_path"]

    try:
        text = extract_text_from_pdf(file_path)

        if not text.strip():
            await update.message.reply_text("متنی برای خلاصه‌سازی پیدا نشد.")
            return

        await update.message.reply_text(
            "در حال خلاصه‌سازی PDF هستم... ⏳ (برای فایل‌های طولانی چند دقیقه طول می‌کشد)"
        )

        summary = await asyncio.to_thread(summarize_text, text)

        if summary.startswith("خطا در هوش مصنوعی:"):
            await update.message.reply_text(summary)
            return

        for part in split_message(f"📚 خلاصه PDF:\n\n{summary}"):
            await update.message.reply_text(part)

    except Exception:
        traceback.print_exc()
        await update.message.reply_text(
            "هنگام خلاصه‌سازی مشکلی پیش آمد."
        )


async def ask_pdf_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_user.id
    subject_id = context.user_data.get("last_pdf_subject_id")

    if not subject_id:
        await update.message.reply_text(
            "اول یک PDF انتخاب و ارسال کن."
        )
        return

    if not context.args:
        await update.message.reply_text(
            "سؤالت رو بعد از دستور /ask بنویس.\nمثال:\n/ask موضوع اصلی این جزوه چیست؟"
        )
        return

    pdfs = get_pdfs(telegram_id, subject_id)

    if not pdfs:
        await update.message.reply_text("برای این درس PDF پیدا نشد.")
        return

    file_path = pdfs[-1]["file_path"]

    try:
        text = extract_text_from_pdf(file_path)

        if not text.strip():
            await update.message.reply_text("متنی از PDF پیدا نشد.")
            return

        question = " ".join(context.args)

        # انتخاب بخش‌های مرتبط با سؤال به‌جای ۳۰۰۰ کاراکتر اول
        text = find_relevant_text(text, question)

        prompt = f"""
تو یک دستیار آموزشی هستی.
فقط بر اساس متن جزوه به سؤال پاسخ بده.
اگر جواب در متن وجود ندارد، صادقانه بگو که در جزوه پیدا نشد.
پاسخ را به فارسی روان و کوتاه بنویس.

متن جزوه:
{text}

سؤال:
{question}

پاسخ:
"""

        await update.message.reply_text("دارم جواب رو از روی جزوه پیدا می‌کنم... ⏳")

        answer = await asyncio.to_thread(ask_ai, prompt)

        if answer.startswith("خطا در هوش مصنوعی:"):
            await update.message.reply_text(answer)
            return

        for part in split_message(f"📖 پاسخ:\n\n{answer}"):
            await update.message.reply_text(part)

    except Exception:
        traceback.print_exc()
        await update.message.reply_text(
            "هنگام پاسخ‌گویی مشکلی پیش آمد."
        )