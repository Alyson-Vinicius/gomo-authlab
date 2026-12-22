
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .database import get_db
from .models import User, AuthSession
from .schemas import UserRegister, UserLogin
from .logger import logger
from .security import (
    hash_password,
    verify_password,
    generate_token,
    hash_token
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

MAX_ATTEMPTS = 5
LOCK_MINUTES = 5
SESSION_MINUTES = 30

bearer_scheme = HTTPBearer(auto_error=False)
DUMMY_HASH = hash_password("dummy-password-not-for-login")


@router.post("/register", status_code=201)
def register(data: UserRegister, db: Session = Depends(get_db)):
    user = User(
        username=data.username.strip().lower(),
        email=data.email.strip().lower(),
        password_hash=hash_password(data.password),
        is_active=True,
        failed_attempts=0
    )

    db.add(user)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        logger.warning("REGISTER_FAILED")

        raise HTTPException(
            status_code=409,
            detail="Nao foi possivel cadastrar o usuario"
        )

    logger.info("REGISTER_SUCCESS | user_id=%s", user.id)

    return {"message": "Usuario cadastrado com sucesso"}


@router.post("/login")
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.username == data.username.strip().lower()
    ).first()

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if not user:
        verify_password(data.password, DUMMY_HASH)

        logger.warning("LOGIN_FAILED")

        raise HTTPException(
            status_code=401,
            detail="Credenciais invalidas"
        )

    if user.locked_until and user.locked_until > now:

        logger.warning(
            "LOGIN_BLOCKED | user_id=%s",
            user.id
        )

        raise HTTPException(
            status_code=429,
            detail="Tente novamente mais tarde"
        )

    if user.locked_until and user.locked_until <= now:
        user.failed_attempts = 0
        user.locked_until = None

    valid = verify_password(
        data.password,
        user.password_hash
    )

    if not valid or not user.is_active:
        user.failed_attempts += 1

        if user.failed_attempts >= MAX_ATTEMPTS:
            user.locked_until = now + timedelta(
                minutes=LOCK_MINUTES
            )

        db.commit()

        logger.warning(
            "LOGIN_FAILED | user_id=%s | attempts=%s",
            user.id,
            user.failed_attempts
        )

        if user.locked_until and user.locked_until > now:
            logger.warning(
                "ACCOUNT_LOCKED | user_id=%s",
                user.id
            )

        raise HTTPException(
            status_code=401,
            detail="Credenciais invalidas"
        )

    user.failed_attempts = 0
    user.locked_until = None

    token = generate_token()

    auth_session = AuthSession(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=now + timedelta(
            minutes=SESSION_MINUTES
        ),
        revoked=False
    )

    db.add(auth_session)
    db.commit()

    logger.info(
        "LOGIN_SUCCESS | user_id=%s",
        user.id
    )

    logger.info(
        "SESSION_CREATED | user_id=%s | session_id=%s",
        user.id,
        auth_session.id
    )

    return {
        "message": "Autenticacao realizada com sucesso",
        "username": user.username,
        "access_token": token,
        "token_type": "bearer",
        "expires_in": SESSION_MINUTES * 60
    }


def get_current_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
):
    if credentials is None:

        logger.warning("ACCESS_DENIED | reason=missing_token")

        raise HTTPException(
            status_code=401,
            detail="Autenticacao necessaria"
        )

    auth_session = db.query(AuthSession).filter(
        AuthSession.token_hash == hash_token(
            credentials.credentials
        )
    ).first()

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if (
        not auth_session
        or auth_session.revoked
        or auth_session.expires_at <= now
    ):

        logger.warning(
            "ACCESS_DENIED | reason=invalid_session"
        )

        raise HTTPException(
            status_code=401,
            detail="Sessao invalida ou expirada"
        )

    user = db.get(User, auth_session.user_id)

    if not user or not user.is_active:

        logger.warning(
            "ACCESS_DENIED | reason=inactive_account"
        )

        raise HTTPException(
            status_code=401,
            detail="Sessao invalida"
        )

    return auth_session


@router.get("/me")
def get_profile(
    auth_session: AuthSession = Depends(get_current_session),
    db: Session = Depends(get_db)
):
    user = db.get(User, auth_session.user_id)

    logger.info(
        "ACCESS_GRANTED | user_id=%s",
        user.id
    )

    return {
        "message": "Acesso autorizado",
        "id": user.id,
        "username": user.username,
        "email": user.email
    }


@router.post("/logout")
def logout(
    auth_session: AuthSession = Depends(get_current_session),
    db: Session = Depends(get_db)
):
    auth_session.revoked = True

    db.commit()

    logger.info(
        "LOGOUT_SUCCESS | user_id=%s",
        auth_session.user_id
    )

    return {
        "message": "Logout realizado com sucesso"
    }
