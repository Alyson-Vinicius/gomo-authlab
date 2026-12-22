from datetime import datetime, timedelta, timezone
from math import ceil
from secrets import compare_digest

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .logger import logger
from .models import AuthSession, User
from .schemas import UserRegister, UserLogin, Recovery
from .security import hash_password, verify_password, generate_token, hash_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
MAX_ATTEMPTS = 5
LOCK_MINUTES = 5
SESSION_MINUTES = 30
COOKIE = "authlab_session"
DUMMY_HASH = hash_password(generate_token())


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def find_user(db, username):
    return db.query(User).filter_by(username=username.lower()).first()


def clear_cookie(response):
    response.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict")


@router.post("/register", status_code=201)
def register(data: UserRegister, db: Session = Depends(get_db)):
    code = generate_token()
    user = User(username=data.username.lower(), email=data.email.lower(),
                password_hash=hash_password(data.password), recovery_hash=hash_token(code))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.info("REGISTER_FAILED")
        raise HTTPException(409, "Não foi possível cadastrar. Confira o usuário e o e-mail.")
    logger.info("REGISTER_SUCCESS | user_id=%s", user.id)
    return {"message": "Conta criada.", "recovery_code": code}


def check_lock(user):
    if user and user.locked_until:
        retry = ceil((user.locked_until - now()).total_seconds())
        if retry > 0:
            logger.warning("LOGIN_BLOCKED | user_id=%s", user.id)
            raise HTTPException(429, "Acesso temporariamente bloqueado.",
                                headers={"Retry-After": str(retry)})


@router.post("/login")
def login(data: UserLogin, request: Request, response: Response, db: Session = Depends(get_db)):
    user = find_user(db, data.username)
    check_lock(user)
    pw_hash = user.password_hash if user else DUMMY_HASH
    db.rollback()
    valid = verify_password(data.password, pw_hash)
    # Read fresh state under a SQLite write lock. Do not hold it during Argon2.
    db.execute(text("BEGIN IMMEDIATE"))
    user = find_user(db, data.username)
    check_lock(user)
    if not user or not user.is_active or user.password_hash != pw_hash:
        db.rollback()
        logger.warning("LOGIN_FAILED")
        raise HTTPException(401, "Usuário ou senha inválidos.")
    if user.locked_until:
        user.locked_until = None
        user.failed_attempts = 0
    if not valid:
        user.failed_attempts += 1
        if user.failed_attempts >= MAX_ATTEMPTS:
            user.locked_until = now() + timedelta(minutes=LOCK_MINUTES)
        db.commit()
        logger.warning("LOGIN_FAILED | user_id=%s | attempts=%s", user.id, user.failed_attempts)
        if user.locked_until:
            logger.warning("ACCOUNT_LOCKED | user_id=%s", user.id)
        raise HTTPException(401, "Usuário ou senha inválidos.")

    user.failed_attempts = 0
    old = request.cookies.get(COOKIE)
    if old:
        db.query(AuthSession).filter_by(token_hash=hash_token(old)).update({"revoked": True})
    token = generate_token()
    duration = SESSION_MINUTES * 60
    session = AuthSession(user_id=user.id, token_hash=hash_token(token),
                          expires_at=now() + timedelta(seconds=duration))
    db.add(session)
    db.commit()
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https", max_age=duration, path="/")
    logger.info("LOGIN_SUCCESS | user_id=%s", user.id)
    logger.info("SESSION_CREATED | user_id=%s | session_id=%s", user.id, session.id)
    return {"message": "Autenticação realizada.", "username": user.username, "expires_in": duration}


def get_current_session(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE)
    current = None
    if token:
        current = db.query(AuthSession).join(User).filter(
            AuthSession.token_hash == hash_token(token), AuthSession.revoked.is_(False),
            AuthSession.expires_at > now(), User.is_active.is_(True)
        ).first()
    if current is None:
        logger.info("ACCESS_DENIED")
        raise HTTPException(401, "Sessão inválida ou expirada.")
    return current


@router.get("/me")
def get_profile(session: AuthSession = Depends(get_current_session), db: Session = Depends(get_db)):
    user = db.get(User, session.user_id)
    logger.info("ACCESS_GRANTED | user_id=%s", user.id)
    return {"id": user.id, "username": user.username, "email": user.email,
            "expires_in": max(0, ceil((session.expires_at - now()).total_seconds()))}


@router.post("/logout")
def logout(response: Response, session: AuthSession = Depends(get_current_session),
           db: Session = Depends(get_db)):
    session.revoked = True
    db.commit()
    clear_cookie(response)
    logger.info("LOGOUT_SUCCESS | user_id=%s", session.user_id)
    return {"message": "Sessão encerrada."}


@router.post("/recover")
def recover(data: Recovery, response: Response, db: Session = Depends(get_db)):
    # High-entropy offline recovery key, replaced after each successful use.
    supplied = hash_token(data.code)
    user = find_user(db, data.username)
    expected = user.recovery_hash if user and user.is_active else None
    db.rollback()
    if not compare_digest(expected or "0" * 64, supplied) or not expected:
        logger.warning("RECOVERY_DENIED")
        raise HTTPException(401, "Usuário ou código inválido.")
    new_hash = hash_password(data.password)
    code = generate_token()
    db.execute(text("BEGIN IMMEDIATE"))
    user = find_user(db, data.username)
    if not user or not user.is_active or user.recovery_hash != expected:
        raise HTTPException(401, "Usuário ou código inválido.")
    user.password_hash = new_hash
    user.recovery_hash = hash_token(code)
    user.failed_attempts = 0
    user.locked_until = None
    db.query(AuthSession).filter_by(user_id=user.id).update({"revoked": True})
    db.commit()
    clear_cookie(response)
    logger.info("RECOVERY_SUCCESS | user_id=%s", user.id)
    return {"message": "Senha atualizada. Entre novamente.", "recovery_code": code}


@router.get("/policy-check")
def check_examples():
    """Compare only fixed, fictional inputs. Nothing is stored or submitted by the user."""
    from pydantic import ValidationError
    from .schemas import NewPassword
    results = []
    for sample in ("curta", "123456789012345", "Um pomar perto do rio!"):
        try:
            NewPassword(username="demo", password=sample)
            accepted = True
        except ValidationError:
            accepted = False
        results.append({"sample": sample, "accepted": accepted})
    return results
