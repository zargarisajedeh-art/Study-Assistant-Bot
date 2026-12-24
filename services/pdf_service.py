import fitz
import os


def extract_text_from_pdf(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError("فایل PDF پیدا نشد.")

    text = ""

    with fitz.open(file_path) as pdf:
        for page in pdf:
            text += page.get_text() + "\n"

    return text


def get_pdf_info(file_path):
    with fitz.open(file_path) as pdf:
        return {
            "page_count": len(pdf),
            "file_name": os.path.basename(file_path)
        }