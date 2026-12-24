import os
import re
import json
import asyncio
import traceback

from telegram import Update
from telegram.ext import ContextTypes

from database.pdfs import get_pdfs
from services.pdf_service import extract_text_from_pdf
from services.ai_service import ask_ai


QUIZ_QUESTION_COUNT = 2


def parse_json_response(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError("پاسخ هوش مصنوعی JSON معتبر نیست.")
        return json.loads(match.group())


def is_bad_option(option):
    """گزینه‌ای که خالی است یا فقط «۱» یا «گزینه ۱» است"""
    return re.fullmatch(r"\s*(گزینه)?\s*[1-4۱-۴]?\s*[).]?\s*", str(option)) is not None


async def generate_quiz(text):
    prompt = f"""
از متن جزوه دقیقاً ۲ سؤال چهارگزینه‌ای بساز.
هر گزینه باید یک عبارت کامل و معنی‌دار از موضوع جزوه باشد.
هرگز به‌جای متن گزینه فقط عدد ننویس.
"answer" شماره گزینه صحیح است (۱ تا ۴) به صورت عدد انگلیسی.
فقط JSON برگردان و چیز دیگری ننویس.

نمونه قالب (موضوع این نمونه را در سؤال‌ها استفاده نکن):
{{"questions": [{{"question": "آب در فشار معمولی در چه دمایی می‌جوشد؟", "options": ["صفر درجه", "پنجاه درجه", "صد درجه", "دویست درجه"], "answer": 3}}]}}

متن جزوه:
{text[:2500]}
"""

    # مدل کوچک گاهی خروجی خراب می‌دهد، پس تا ۳ بار تلاش می‌کنیم
    for attempt in range(3):
        response = await asyncio.to_thread(ask_ai, prompt, 600, 600)

        if response.startswith("خطا در هوش مصنوعی:"):
            raise RuntimeError(response)

        try:
            valid = []
            for q in parse_json_response(response)["questions"]:
                options = q.get("options")
                answer = int(q.get("answer"))
                if (
                    q.get("question")
                    and "می‌جوشد" not in q["question"]
                    and isinstance(options, list)
                    and len(options) == 4
                    and len(set(map(str, options))) == 4
                    and not any(is_bad_option(o) for o in options)
                    and 1 <= answer <= 4
                ):
                    valid.append({
                        "question": q["question"],
                        "options": options,
                        "answer_number": answer
                    })
        except (ValueError, KeyError, TypeError, AttributeError):
            continue

        if len(valid) >= QUIZ_QUESTION_COUNT:
            return valid[:QUIZ_QUESTION_COUNT]

    raise ValueError("هیچ سؤال معتبری ساخته نشد.")


def format_question(question, index, total):
    message = f"📝 سؤال {index + 1} از {total}\n\n{question['question']}\n"

    for i, option in enumerate(question["options"], start=1):
        message += f"\n{i}) {option}"

    message += "\n\nشماره گزینه صحیح را ارسال کن."
    return message


async def quiz_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_user.id
    subject_id = context.user_data.get("last_pdf_subject_id")

    if not subject_id:
        await update.message.reply_text(
            "ابتدا یک درس انتخاب کن و فایل PDF آن را بفرست."
        )
        return

    pdfs = get_pdfs(telegram_id, subject_id)

    if not pdfs:
        await update.message.reply_text("برای این درس فایل PDF پیدا نشد.")
        return

    file_path = pdfs[-1]["file_path"]

    if not os.path.exists(file_path):
        await update.message.reply_text(
            "فایل PDF پیدا نشد. لطفاً دوباره آن را ارسال کن."
        )
        return

    if context.user_data.get("active_quiz"):
        await update.message.reply_text(
            "یک آزمون فعال داری. ابتدا آن را تمام کن یا /quiz_cancel بفرست."
        )
        return

    try:
        await update.message.reply_text(
            "در حال طراحی آزمون هستم... ⏳ (ممکن است چند دقیقه طول بکشد)"
        )

        text = await asyncio.to_thread(extract_text_from_pdf, file_path)

        if not text.strip():
            await update.message.reply_text("متنی برای طراحی آزمون پیدا نشد.")
            return

        questions = await generate_quiz(text)

        context.user_data["active_quiz"] = {
            "questions": questions,
            "current_index": 0,
            "score": 0
        }

        await update.message.reply_text(
            f"🎓 آزمون آماده شد! {len(questions)} سؤال چهارگزینه‌ای.\n"
            "برای لغو: /quiz_cancel\n\n"
            + format_question(questions[0], 0, len(questions))
        )

    except Exception:
        traceback.print_exc()
        await update.message.reply_text(
            "در ساخت آزمون مشکلی پیش آمد. لطفاً دوباره تلاش کن."
        )


async def quiz_answer_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    quiz = context.user_data.get("active_quiz")

    if not quiz:
        return

    if not update.message or not update.message.text:
        return

    # تبدیل عدد فارسی و عربی به انگلیسی
    answer_text = update.message.text.strip().translate(
        str.maketrans("۱۲۳۴١٢٣٤", "12341234")
    )

    if answer_text not in ("1", "2", "3", "4"):
        await update.message.reply_text("لطفاً فقط عدد ۱ تا ۴ بفرست.")
        return

    index = quiz["current_index"]
    questions = quiz["questions"]
    question = questions[index]

    correct = question["answer_number"]

    if int(answer_text) == correct:
        quiz["score"] += 1
        await update.message.reply_text("✅ درسته!")
    else:
        correct_option = question["options"][correct - 1]
        await update.message.reply_text(
            f"❌ اشتباه بود.\nپاسخ درست: {correct}) {correct_option}"
        )

    quiz["current_index"] += 1

    if quiz["current_index"] >= len(questions):
        score = quiz["score"]
        total = len(questions)
        context.user_data.pop("active_quiz", None)

        await update.message.reply_text(
            "🏆 آزمون تمام شد!\n"
            f"پاسخ‌های درست: {score} از {total}\n\n"
            "برای آزمون جدید /quiz را بفرست."
        )
    else:
        next_index = quiz["current_index"]
        await update.message.reply_text(
            format_question(questions[next_index], next_index, len(questions))
        )


async def quiz_cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.pop("active_quiz", None):
        await update.message.reply_text("آزمون لغو شد.")
    else:
        await update.message.reply_text("در حال حاضر آزمون فعالی نداری.")
