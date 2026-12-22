from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.auth import COOKIE, now
from backend.database import SessionLocal
from backend.main import app
from backend.models import AuthSession, User
from backend.security import hash_token


@pytest.fixture
def client():
    with TestClient(app, headers={"Origin": "http://testserver"}) as client:
        yield client


@pytest.fixture
def account(client):
    username = f"teste_{uuid4().hex[:10]}"
    creds = dict(username=username, password="Uma frase de teste para o laboratório")
    response = client.post("/auth/register", json={**creds, "email": f"{username}@example.com"})
    assert response.status_code == 201
    return creds, response.json()["recovery_code"]


def test_complete_authentication_flow(client, account):
    creds, _ = account
    login = client.post("/auth/login", json=creds)
    assert login.status_code == 200
    assert "access_token" not in login.json()
    assert "httponly" in login.headers["set-cookie"].lower()
    assert "samesite=strict" in login.headers["set-cookie"].lower()
    assert client.get("/auth/me").json()["username"] == creds["username"]
    digest = hash_token(client.cookies[COOKIE])
    assert client.post("/auth/logout").status_code == 200
    assert client.get("/auth/me").status_code == 401
    with SessionLocal() as db:
        assert db.query(AuthSession).filter_by(token_hash=digest).one().revoked


def test_expired_session_denied(client, account):
    creds, _ = account
    assert client.post("/auth/login", json=creds).status_code == 200
    with SessionLocal() as db:
        session = db.query(AuthSession).filter_by(token_hash=hash_token(client.cookies[COOKIE])).one()
        session.expires_at = now() - timedelta(minutes=1)
        db.commit()
    assert client.get("/auth/me").status_code == 401


def test_locked_account_denied(client, account):
    creds, _ = account
    with SessionLocal() as db:
        user = db.query(User).filter_by(username=creds["username"]).one()
        user.failed_attempts = 5
        user.locked_until = now() + timedelta(minutes=5)
        db.commit()
    result = client.post("/auth/login", json=creds)
    assert result.status_code == 429
    assert 0 < int(result.headers["retry-after"]) <= 300
    assert COOKIE not in client.cookies


def test_recovery_rotates_key_and_revokes_sessions(client, account):
    creds, code = account
    assert client.post("/auth/login", json=creds).status_code == 200
    uid = client.get("/auth/me").json()["id"]
    changed = {**creds, "password": "Nova frase de teste para o laboratório"}
    result = client.post("/auth/recover", json={**changed, "code": code})
    assert result.status_code == 200
    new_code = result.json()["recovery_code"]
    assert new_code != code
    with SessionLocal() as db:
        assert db.get(User, uid).recovery_hash == hash_token(new_code)
        assert db.query(AuthSession).filter_by(user_id=uid, revoked=False).count() == 0
    assert client.post("/auth/login", json=changed).status_code == 200


def test_origin_validation(client):
    assert client.post("/auth/logout", headers={"Origin":"http://untrusted.invalid"}).status_code == 403


def test_validation_does_not_reflect_input(client):
    data = dict(username="teste", email="teste@example.org", password="segredo-curto")
    result = client.post("/auth/register", json=data)
    assert result.status_code == 422
    assert data["password"] not in result.text


def test_policy_examples(client):
    assert [row["accepted"] for row in client.get("/auth/policy-check").json()] == [False, False, True]


def test_web_files(client):
    for path in ("/", "/account.js", "/shop.js", "/style.css", "/account.css", "/hero.png", "/sucos.png"):
        assert client.get(path).status_code == 200
