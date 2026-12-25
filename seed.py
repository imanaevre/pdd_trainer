from auth import hash_password
from db import ROOT, connect
from questions import add_question
from validation import read_questions


def seed():
    rows = read_questions((ROOT / "data/questions.csv").read_bytes())
    with connect() as db:
        db.execute((ROOT / "schema.sql").read_text(encoding="utf-8"))
        for name, password, role in [("admin", "AdminPdd1", "admin"),
                                     ("student", "Student1", "student")]:
            db.execute("""
                INSERT INTO users (username, password_hash, role)
                VALUES (%s, %s, %s) ON CONFLICT (username) DO NOTHING
            """, (name, hash_password(password), role))
        count = sum(1 for row in rows if add_question(db, row))
    print(f"База готова. Добавлено вопросов — {count}.")


if __name__ == "__main__":
    seed()
