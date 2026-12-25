import hashlib
import secrets

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from db import get_db, templates
from validation import check_login

router = APIRouter()


class AccessError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600000)
    return salt + "$" + digest.hex()


def matches(password, saved):
    salt = saved.split("$")[0]
    return secrets.compare_digest(saved, hash_password(password, salt))


def current_user(request: Request, db=Depends(get_db)):
    token = request.cookies.get("session", "")
    if len(token) == 64 and token.isascii() and token.isalnum():
        user = db.execute("""
            SELECT u.id, u.username, u.role FROM users u
            JOIN sessions s ON s.user_id = u.id
            WHERE s.token = %s AND s.expires_at > now()
        """, (token,)).fetchone()
        if user:
            return user
    raise AccessError(401, "Войдите в аккаунт, чтобы продолжить.")


def admin_only(user=Depends(current_user)):
    if user["role"] != "admin":
        raise AccessError(403, "Управлять вопросами может только администратор.")
    return user


def start_session(db, user_id):
    token = secrets.token_hex(32)
    db.execute("DELETE FROM sessions WHERE expires_at <= now()")
    db.execute("""
        INSERT INTO sessions (token, user_id, expires_at)
        VALUES (%s, %s, now() + interval '14 days')
    """, (token, user_id))
    response = RedirectResponse("/", status_code=303)
    response.set_cookie("session", token, max_age=14 * 86400, httponly=True, samesite="lax")
    return response


@router.get("/login")
@router.get("/register")
def auth_page(request: Request):
    return templates.TemplateResponse(request, "auth.html",
                                      {"register": request.url.path == "/register"})


@router.post("/login")
@router.post("/register")
def authenticate(request: Request, username: str = Form(), password: str = Form(),
                 db=Depends(get_db)):
    register = request.url.path == "/register"
    try:
        username = check_login(username, password)
        if register:
            user = db.execute("""
                INSERT INTO users (username, password_hash) VALUES (%s, %s)
                ON CONFLICT (username) DO NOTHING RETURNING id
            """, (username, hash_password(password))).fetchone()
            if not user:
                raise ValueError("Этот логин уже занят.")
        else:
            user = db.execute("SELECT * FROM users WHERE username = %s", (username,)).fetchone()
            if not user or not matches(password, user["password_hash"]):
                raise ValueError("Неверный логин или пароль.")
        return start_session(db, user["id"])
    except ValueError as error:
        return templates.TemplateResponse(request, "auth.html", {
            "register": register, "error": str(error), "username": username[:30]
        }, status_code=400)


@router.post("/logout")
def logout(request: Request, db=Depends(get_db), user=Depends(current_user)):
    db.execute("DELETE FROM sessions WHERE token = %s", (request.cookies["session"],))
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("session")
    return response
