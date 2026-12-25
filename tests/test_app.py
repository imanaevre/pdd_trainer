import pytest
from pydantic import ValidationError

from auth import AccessError, admin_only, hash_password, matches
from validation import Answer, check_login, check_question, read_questions

HEADER = b"topic;question;a;b;c;correct;explanation\n"
ROW = b"Road;Stop?;Yes;No;Sometimes;2;Rule 1\n"


def test_login_normalization():
    assert check_login("  Ученик_1 ", "Пароль123") == "ученик_1"


def test_bad_username():
    with pytest.raises(ValueError):
        check_login("Test name", "Password1")


def test_short_password():
    with pytest.raises(ValueError):
        check_login("student", "12345")


def test_password_hash():
    saved = hash_password("Password1")
    assert "Password1" not in saved
    assert matches("Password1", saved)
    assert not matches("Password2", saved)


def test_student_cannot_manage_questions():
    with pytest.raises(AccessError) as error:
        admin_only({"role": "student"})
    assert error.value.status == 403


def test_valid_csv():
    rows = read_questions(HEADER + ROW)
    assert len(rows) == 1
    assert rows[0]["correct"] == 2


def test_invalid_second_row():
    with pytest.raises(ValueError, match="Строка 3"):
        read_questions(HEADER + ROW + ROW.replace(b";2;", b";4;"))


def test_repeat_options():
    row = dict(topic="ПДД", question="Вопрос?", a="Да", b=" да ", c="Нет",
               correct="1", explanation="Правило")
    with pytest.raises(ValueError, match="отличаться"):
        check_question(row)


def test_empty_csv():
    with pytest.raises(ValueError, match="нет вопросов"):
        read_questions(HEADER)


def test_answer_out_of_range():
    with pytest.raises(ValidationError):
        Answer(choice=4, version=1)
