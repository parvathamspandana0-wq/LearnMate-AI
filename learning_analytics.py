
import sqlite3
import json
from pathlib import Path


# Use the same database as the Quiz Generator
DATABASE_PATH = Path(__file__).resolve().parent / "learnmate_quiz_cache.db"


def get_connection():
    """Connect to the LearnMate database and create the history table."""

    connection = sqlite3.connect(DATABASE_PATH, timeout=15)
    connection.row_factory = sqlite3.Row

    connection.execute("""
        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id TEXT UNIQUE NOT NULL,
            student_name TEXT NOT NULL,
            subject TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage REAL NOT NULL,
            wrong_questions TEXT,
            attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    return connection


def save_quiz_result(
    quiz_id,
    student_name,
    subject,
    difficulty,
    score,
    total_questions,
    wrong_questions
):
    """Save a student's quiz result only once."""

    if not quiz_id:
        raise ValueError("A valid quiz ID is required.")

    percentage = (
        (score / total_questions) * 100
        if total_questions > 0 else 0
    )

    with get_connection() as connection:
        connection.execute("""
            INSERT OR IGNORE INTO quiz_attempts (
                quiz_id,
                student_name,
                subject,
                difficulty,
                score,
                total_questions,
                percentage,
                wrong_questions
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            quiz_id,
            student_name.strip() or "Student",
            subject,
            difficulty,
            score,
            total_questions,
            percentage,
            json.dumps(wrong_questions)
        ))

        connection.commit()


def get_quiz_history(student_name=None):
    """Retrieve quiz attempts."""

    with get_connection() as connection:

        if student_name:
            rows = connection.execute("""
                SELECT *
                FROM quiz_attempts
                WHERE student_name = ?
                ORDER BY attempted_at DESC, id DESC
            """, (student_name.strip(),)).fetchall()

        else:
            rows = connection.execute("""
                SELECT *
                FROM quiz_attempts
                ORDER BY attempted_at DESC, id DESC
            """).fetchall()

    return [dict(row) for row in rows]


def get_performance_summary(student_name=None):
    """Calculate overall student performance."""

    history = get_quiz_history(student_name)

    if not history:
        return {
            "total_attempts": 0,
            "average_score": 0,
            "highest_score": 0,
            "average_percentage": 0
        }

    percentages = [item["percentage"] for item in history]

    return {
        "total_attempts": len(history),
        "average_score": round(
            sum(percentages) / len(percentages), 2
        ),
        "highest_score": round(max(percentages), 2),
        "average_percentage": round(
            sum(percentages) / len(percentages), 2
        )
    }


def get_subject_performance(student_name=None):
    """Calculate average performance for each subject."""

    history = get_quiz_history(student_name)
    subject_data = {}

    for item in history:
        subject = item["subject"]

        if subject not in subject_data:
            subject_data[subject] = []

        subject_data[subject].append(item["percentage"])

    result = {}

    for subject, scores in subject_data.items():
        result[subject] = round(
            sum(scores) / len(scores), 2
        )

    return result
