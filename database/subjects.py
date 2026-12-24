from database.db import get_connection


def add_subject(telegram_id, subject_name):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO subjects (telegram_id, subject_name)
            VALUES (?, ?)
            """,
            (telegram_id, subject_name)
        )

        connection.commit()


def get_subjects(telegram_id):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT * FROM subjects
            WHERE telegram_id = ?
            ORDER BY id
            """,
            (telegram_id,)
        ).fetchall()


def delete_subject(telegram_id, subject_id):
    """حذف درس و رکوردهای PDF آن"""
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM subjects WHERE id = ? AND telegram_id = ?",
            (subject_id, telegram_id)
        )

        if cursor.rowcount > 0:
            connection.execute(
                "DELETE FROM pdfs WHERE subject_id = ? AND telegram_id = ?",
                (subject_id, telegram_id)
            )

        connection.commit()
        return cursor.rowcount > 0
