from fastapi import APIRouter, Depends, Form, HTTPException, Path, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse

from auth import admin_only
from db import ROOT, get_db, templates
from validation import check_question, read_questions, MAX_SIZE

router = APIRouter(prefix="/questions")
question_id = Path(ge=1, le=2147483647)


def find_question(db, qid):
    row = db.execute("SELECT * FROM questions WHERE id = %s", (qid,)).fetchone()
    if not row:
        raise HTTPException(404, "Вопрос не найден.")
    return row


def add_question(db, data):
    return db.execute("""
        INSERT INTO questions (topic, question, a, b, c, correct, explanation)
        VALUES (%(topic)s, %(question)s, %(a)s, %(b)s, %(c)s, %(correct)s, %(explanation)s)
        ON CONFLICT (question) DO NOTHING RETURNING id
    """, data).fetchone()


@router.get("")
def catalog(request: Request, user=Depends(admin_only), db=Depends(get_db)):
    rows = db.execute("SELECT id, topic, question FROM questions ORDER BY id DESC").fetchall()
    return templates.TemplateResponse(request, "catalog.html", {"user": user, "rows": rows})


@router.get("/sample")
def sample(user=Depends(admin_only)):
    return FileResponse(ROOT / "data/sample.csv", filename="sample.csv")


@router.post("/import")
def upload(request: Request, file: UploadFile, user=Depends(admin_only), db=Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Выберите файл CSV.")
    try:
        rows = read_questions(file.file.read(MAX_SIZE + 1))
    except ValueError as error:
        raise HTTPException(400, str(error)) from None
    count = sum(1 for row in rows if add_question(db, row))
    message = f"Добавлено вопросов — {count}. Пропущено повторов — {len(rows) - count}."
    return templates.TemplateResponse(request, "message.html", {
        "user": user, "message": message, "title": "Загрузка завершена", "back": "/questions"
    })


@router.get("/new")
def new_form(request: Request, user=Depends(admin_only)):
    return templates.TemplateResponse(request, "form.html", {"user": user, "q": {}})


@router.get("/{qid}")
def detail(request: Request, qid: int = question_id, user=Depends(admin_only), db=Depends(get_db)):
    return templates.TemplateResponse(request, "detail.html",
                                      {"user": user, "q": find_question(db, qid)})


@router.get("/{qid}/edit")
def edit_form(request: Request, qid: int = question_id, user=Depends(admin_only), db=Depends(get_db)):
    return templates.TemplateResponse(request, "form.html",
                                      {"user": user, "q": find_question(db, qid)})


def question_form(topic: str = Form(), question: str = Form(), a: str = Form(),
                  b: str = Form(), c: str = Form(), correct: str = Form(),
                  explanation: str = Form()):
    return {"topic": topic, "question": question, "a": a, "b": b,
            "c": c, "correct": correct, "explanation": explanation}


@router.post("/new")
def create(request: Request, user=Depends(admin_only), db=Depends(get_db),
           data=Depends(question_form)):
    return save(request, user, db, data, None)


@router.post("/{qid}/edit")
def update(request: Request, qid: int = question_id, user=Depends(admin_only),
           db=Depends(get_db), data=Depends(question_form)):
    find_question(db, qid)
    return save(request, user, db, data, qid)


def save(request, user, db, data, qid):
    try:
        clean = check_question(data)
        if qid is None:
            row = add_question(db, clean)
            if not row:
                raise ValueError("Такой вопрос уже есть.")
            qid = row["id"]
        else:
            duplicate = db.execute("SELECT id FROM questions WHERE question = %s AND id <> %s",
                                   (clean["question"], qid)).fetchone()
            if duplicate:
                raise ValueError("Такой вопрос уже есть.")
            db.execute("""
                UPDATE questions SET topic=%(topic)s, question=%(question)s,
                    a=%(a)s, b=%(b)s, c=%(c)s, correct=%(correct)s,
                    explanation=%(explanation)s, version=version+1 WHERE id=%(id)s
            """, {**clean, "id": qid})
        return RedirectResponse(f"/questions/{qid}", status_code=303)
    except ValueError as error:
        return templates.TemplateResponse(request, "form.html", {
            "user": user, "q": {**data, "id": qid}, "error": str(error)
        }, status_code=400)


@router.post("/{qid}/delete")
def delete(qid: int = question_id, user=Depends(admin_only), db=Depends(get_db)):
    find_question(db, qid)
    db.execute("DELETE FROM questions WHERE id = %s", (qid,))
    return RedirectResponse("/questions", status_code=303)
