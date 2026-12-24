import re
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

# حروف چینی، ژاپنی و کره‌ای که گاهی مدل وسط فارسی می‌نویسه
CJK_PATTERN = re.compile(
    r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]+"
)


def ask_ai(prompt, max_tokens=1200, timeout=180):
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "تو یک دستیار آموزشی فارسی هستی. "
                            "فقط از اطلاعاتی که در متن آمده استفاده می‌کنی "
                            "و هیچ چیزی از خودت اضافه نمی‌کنی. "
                            "فقط و فقط به زبان فارسی بنویس. "
                            "هرگز از حروف چینی، ژاپنی یا کره‌ای استفاده نکن."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_ctx": 8192,
                    "num_predict": max_tokens
                }
            },
            timeout=timeout
        )

        response.raise_for_status()
        data = response.json()

        result = data["message"]["content"]
        result = CJK_PATTERN.sub("", result).strip()

        return result if result else "خطا در هوش مصنوعی: مدل پاسخ خالی برگرداند."

    except requests.exceptions.ConnectionError:
        return "خطا در هوش مصنوعی: ارتباط با Ollama برقرار نشد. مطمئن شو Ollama روشن است."

    except requests.exceptions.Timeout:
        return "خطا در هوش مصنوعی: زمان پاسخ‌گویی مدل تمام شد."

    except requests.exceptions.HTTPError as error:
        return f"خطا در هوش مصنوعی: خطای سرور Ollama: {error}"

    except Exception as error:
        return f"خطا در هوش مصنوعی: {error}"


def clean_output(text):
    text = re.sub(r"^\s*(خلاصه(ی)? نهایی|خلاصه)\s*:?\s*\n", "", text.strip())
    return text.strip()


def split_text(text, chunk_size=3000, overlap=200):
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            cut = text.rfind("\n", start, end)
            if cut > start + chunk_size // 2:
                end = cut

        chunks.append(text[start:end])

        if end >= len(text):
            break

        start = end - overlap

    return chunks


def summarize_text(text):
    text = text.strip()

    if not text:
        return "متنی برای خلاصه‌سازی وجود ندارد."

    chunks = split_text(text)
    parts = []

    for i, chunk in enumerate(chunks, 1):
        prompt = f"""
متن زیر بخشی از یک جزوه است.
مهم‌ترین نکته‌های آن را به صورت فهرست کوتاه فارسی بنویس.

قوانین:
- بین ۵ تا ۸ نکته بنویس و هر نکته فقط یک جمله باشد.
- فقط چیزهایی را بنویس که صریحاً در متن آمده است.
- نام شهرها، افراد، عددها و اصطلاحات را دقیقاً مثل متن بنویس.
- موضوع‌های مختلف را با هم قاطی نکن و نتیجه‌گیری از خودت اضافه نکن.
- هر نکته را با «-» شروع کن.

متن:
{chunk}

نکته‌ها:
"""
        result = ask_ai(prompt, max_tokens=1200, timeout=300)

        if result.startswith("خطا در هوش مصنوعی:"):
            return result

        parts.append(f"بخش {i}:\n{clean_output(result)}")

    return "\n\n".join(parts)