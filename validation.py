import csv
import io
import re

from pydantic import BaseModel, ConfigDict, Field

COLUMNS = ["topic", "question", "a", "b", "c", "correct", "explanation"]
MAX_SIZE = 512 * 1024


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    choice: int = Field(ge=1, le=3)
    version: int = Field(ge=1, le=2147483647)


def check_login(username, password):
    name = username.strip().lower()
    if not re.fullmatch(r"[a-zа-яё0-9_]{3,30}", name):
        raise ValueError("Логин должен содержать от 3 до 30 букв, цифр или знаков _.")
    if not 8 <= len(password) <= 128 or not password.strip():
        raise ValueError("Введите пароль длиной от 8 до 128 символов. Одних пробелов недостаточно.")
    return name


def check_question(row):
    if set(row) != set(COLUMNS) or not all(row.values()):
        raise ValueError("Нужны все семь полей вопроса.")
    data = {key: value.strip() for key, value in row.items()}
    limits = {"topic": 60, "question": 400, "a": 200, "b": 200, "c": 200, "explanation": 600}
    for field, limit in limits.items():
        value = data[field]
        if not value or len(value) > limit or "\x00" in value:
            raise ValueError(f"Проверьте поле «{field}». Допустимо от 1 до {limit} символов.")
    if len({data[k].casefold() for k in ("a", "b", "c")}) != 3:
        raise ValueError("Варианты ответа должны отличаться.")
    if data["correct"] not in ("1", "2", "3"):
        raise ValueError("Номер правильного ответа должен быть от 1 до 3.")
    data["correct"] = int(data["correct"])
    return data


def read_questions(content):
    if len(content) > MAX_SIZE:
        raise ValueError("Файл больше 512 КБ.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("Сохраните CSV в кодировке UTF-8.") from None
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=";", strict=True)
    rows = []
    try:
        if reader.fieldnames != COLUMNS:
            raise ValueError("Заголовок CSV не совпадает с образцом.")
        for row in reader:
            try:
                rows.append(check_question(row))
            except ValueError as error:
                raise ValueError(f"Строка {reader.line_num}. {error}") from None
    except csv.Error:
        raise ValueError("Не удалось прочитать CSV. Проверьте разделители и кавычки.") from None
    if not rows:
        raise ValueError("В файле нет вопросов.")
    return rows
