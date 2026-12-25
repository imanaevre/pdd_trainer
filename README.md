# Тренажёр ПДД

Веб-приложение на FastAPI для подготовки к экзамену по ПДД и повторения вопросов, в которых были ошибки.

## Первый запуск

Нужны Python 3.11+ и запущенный PostgreSQL.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
createdb pdd_trainer
python seed.py
python -m uvicorn main:app
```

Откройте http://127.0.0.1:8000.

Тесты — `python -m pytest -q`.
