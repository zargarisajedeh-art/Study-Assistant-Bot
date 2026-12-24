# AI Study Assistant

ربات تلگرامی دستیار مطالعه: مدیریت درس‌ها، خلاصه‌سازی PDF، پرسش از جزوه و آزمون چهارگزینه‌ای.

دانشجو: ساجده زرگری
استاد: سرکار خانم منتظری

## اجرا در ویندوز

```
ollama pull qwen2.5:3b
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe main.py
```

قبل از خط آخر، فایل `.env` بسازید و داخلش `BOT_TOKEN=توکن_ربات` بنویسید.
