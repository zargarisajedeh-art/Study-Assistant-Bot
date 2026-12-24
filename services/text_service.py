import re


def clean_text(text):
    """پاک‌سازی متن استخراج‌شده از PDF"""

    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def split_text(text, chunk_size=1000, overlap=200):
    """تقسیم متن به بخش‌های کوچک‌تر"""

    text = clean_text(text)
    chunks = []

    start = 0

    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])

        start += chunk_size - overlap

    return chunks