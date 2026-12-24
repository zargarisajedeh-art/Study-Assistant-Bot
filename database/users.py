from database.db import get_connection


def add_user(telegram_id, username=None):
    """ثبت کاربر جدید در دیتابیس"""

    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO users (telegram_id, username)
            VALUES (?, ?)
            """,
            (telegram_id, username)
        )

        connection.commit()


def get_user(telegram_id):
    """دریافت اطلاعات کاربر"""

    with get_connection() as connection:
        user = connection.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (telegram_id,)
        ).fetchone()

        return user