from datetime import datetime, timedelta, timezone

from backend.database import SessionLocal
from backend.models import AuthSession
from backend.security import hash_token
from uuid import uuid4
from backend.models import User

from fastapi.testclient import TestClient

from backend.main import app


def test_complete_authentication_flow():

    username = f"teste_{uuid4().hex[:10]}"
    password = "AuthLab@Integracao2026!"

    with TestClient(app) as client:

        # 1. Cadastro
        register = client.post(
            "/auth/register",
            json={
                "username": username,
                "email": f"{username}@example.com",
                "password": password
            }
        )

        assert register.status_code == 201

        # 2. Login
        login = client.post(
            "/auth/login",
            json={
                "username": username,
                "password": password
            }
        )

        assert login.status_code == 200

        token = login.json()["access_token"]

        headers = {
            "Authorization": f"Bearer {token}"
        }

        # 3. Acesso autenticado
        profile = client.get(
            "/auth/me",
            headers=headers
        )

        assert profile.status_code == 200
        assert profile.json()["username"] == username

        # 4. Logout
        logout = client.post(
            "/auth/logout",
            headers=headers
        )

        assert logout.status_code == 200

        # 5. Verificar revogacao
        access = client.get(
            "/auth/me",
            headers=headers
        )

        assert access.status_code == 401


def test_expired_session_denied():

    username = f"teste_{uuid4().hex[:10]}"
    password = "AuthLab@Integracao2026!"

    with TestClient(app) as client:

        register = client.post(
            "/auth/register",
            json={
                "username": username,
                "email": f"{username}@example.com",
                "password": password
            }
        )

        assert register.status_code == 201

        login = client.post(
            "/auth/login",
            json={
                "username": username,
                "password": password
            }
        )

        assert login.status_code == 200

        token = login.json()["access_token"]

        headers = {
            "Authorization": f"Bearer {token}"
        }

        # Verificar acesso antes da expiracao
        response = client.get(
            "/auth/me",
            headers=headers
        )

        assert response.status_code == 200

        # Simular a passagem do tempo na sessao de teste
        with SessionLocal() as db:

            session = db.query(AuthSession).filter(
                AuthSession.token_hash == hash_token(token)
            ).first()

            assert session is not None

            session.expires_at = (
                datetime.now(timezone.utc).replace(tzinfo=None)
                - timedelta(minutes=1)
            )

            db.commit()

        # Verificar acesso depois da expiracao
        response = client.get(
            "/auth/me",
            headers=headers
        )

        assert response.status_code == 401


def test_locked_account_denied():

    username = f"teste_{uuid4().hex[:10]}"
    password = "AuthLab@Integracao2026!"

    with TestClient(app) as client:

        register = client.post(
            "/auth/register",
            json={
                "username": username,
                "email": f"{username}@example.com",
                "password": password
            }
        )

        assert register.status_code == 201

        # Preparar uma conta ficticia bloqueada
        with SessionLocal() as db:

            user = db.query(User).filter(
                User.username == username
            ).first()

            assert user is not None

            user.failed_attempts = 5
            user.locked_until = (
                datetime.now(timezone.utc).replace(tzinfo=None)
                + timedelta(minutes=5)
            )

            db.commit()

        # Verificar se o bloqueio impede o login
        response = client.post(
            "/auth/login",
            json={
                "username": username,
                "password": password
            }
        )

        assert response.status_code == 429
        assert "access_token" not in response.json()
