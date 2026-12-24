from database.db import get_connection


def add_pdf(telegram_id, subject_id, file_name, file_path):
    """ثبت اطلاعات فایل PDF"""

    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS pdfs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            INSERT INTO pdfs
            (telegram_id, subject_id, file_name, file_path)
            VALUES (?, ?, ?, ?)
        """, (telegram_id, subject_id, file_name, file_path))

        connection.commit()


def get_pdfs(telegram_id, subject_id):
    """دریافت PDFهای یک درس"""

    with get_connection() as connection:
        return connection.execute("""
            SELECT * FROM pdfs
            WHERE telegram_id = ? AND subject_id = ?
        """, (telegram_id, subject_id)).fetchall()