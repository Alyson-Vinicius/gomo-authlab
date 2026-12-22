
from fastapi.testclient import TestClient

from backend.main import app
from backend.security import hash_password, verify_password


def test_api_health():
    with TestClient(app) as client:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


def test_password_hash():
    password = "AuthLab@Teste2026!"

    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2id$")
    assert verify_password(password, hashed)


def test_invalid_password():
    hashed = hash_password("AuthLab@Teste2026!")

    assert not verify_password("SenhaIncorreta", hashed)


def test_weak_password_registration():
    with TestClient(app) as client:
        response = client.post(
            "/auth/register",
            json={
                "username": "teste",
                "email": "teste@example.com",
                "password": "123"
            }
        )

        assert response.status_code == 422


def test_unauthenticated_access():
    with TestClient(app) as client:
        response = client.get("/auth/me")

        assert response.status_code == 401




