from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

import auth
import questions
from db import ROOT, get_db, templates
from validation import Answer

app = FastAPI(title="ПДД Практика")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.include_router(auth.router)
app.include_router(questions.router)


def error_page(request, code, message):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": message}, status_code=code)
    back = "/questions" if request.url.path.startswith("/questions") and code != 403 else "/"
    return templates.TemplateResponse(request, "message.html", {
        "title": f"Ошибка {code}", "message": message, "back": back, "failed": True
    }, status_code=code)


@app.exception_handler(auth.AccessError)
async def access_error(request: Request, exc: auth.AccessError):
    if exc.status == 401 and not request.url.path.startswith("/api/"):
        return RedirectResponse("/login", status_code=303)
    return error_page(request, exc.status, exc.message)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return error_page(request, exc.status_code, exc.detail)


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    return error_page(request, 422, "Проверьте формат данных и заполните все обязательные поля.")


@app.get("/")
def home(request: Request, user=Depends(auth.current_user), db=Depends(get_db)):
    total = db.execute("SELECT count(*) AS n FROM questions").fetchone()["n"]
    mistakes = db.execute("""
        SELECT q.id, q.topic, q.question FROM questions q
        JOIN mistakes m ON m.question_id = q.id WHERE m.user_id = %s ORDER BY q.id
    """, (user["id"],)).fetchall()
    return templates.TemplateResponse(request, "home.html", {
        "user": user, "total": total, "mistakes": mistakes, "size": min(total, 10)
    })


@app.get("/practice/{mode}")
def practice(request: Request, mode: Literal["all", "mistakes"],
             user=Depends(auth.current_user), db=Depends(get_db)):
    # Правильный вариант и объяснение остаются на сервере до проверки.
    if mode == "mistakes":
        rows = db.execute("""
            SELECT q.id, q.topic, q.question, q.a, q.b, q.c, q.version
            FROM questions q JOIN mistakes m ON m.question_id = q.id
            WHERE m.user_id = %s ORDER BY random()
        """, (user["id"],)).fetchall()
    else:
        rows = db.execute("""
            SELECT id, topic, question, a, b, c, version FROM questions
            ORDER BY random() LIMIT 10
        """).fetchall()
    return templates.TemplateResponse(request, "practice.html", {
        "user": user, "rows": rows, "review": mode == "mistakes"
    })


@app.post("/api/answer/{qid}")
def answer(data: Answer, qid: int = Path(ge=1, le=2147483647),
           user=Depends(auth.current_user), db=Depends(get_db)):
    q = questions.find_question(db, qid)
    if q["version"] != data.version:
        raise HTTPException(409, "Вопрос изменился. Начните тренировку заново.")
    pair = (user["id"], qid)
    if data.choice == q["correct"]:
        db.execute("DELETE FROM mistakes WHERE user_id = %s AND question_id = %s", pair)
    else:
        db.execute("""
            INSERT INTO mistakes (user_id, question_id) VALUES (%s, %s)
            ON CONFLICT DO NOTHING
        """, pair)
    return {"correct": q["correct"], "explanation": q["explanation"]}
