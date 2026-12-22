
from datetime import datetime, timedelta, timezone

from backend.security import generate_token, hash_token
from backend.models import AuthSession


def test_token_generation():
    token = generate_token()

    assert isinstance(token, str)
    assert len(token) >= 32


def test_unique_tokens():
    token1 = generate_token()
    token2 = generate_token()

    assert token1 != token2


def test_token_hash():
    token = generate_token()
    hashed = hash_token(token)

    assert hashed != token
    assert len(hashed) == 64
    assert hash_token(token) == hashed


def test_session_expiration():
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    session = AuthSession(
        user_id=1,
        token_hash=hash_token(generate_token()),
        expires_at=now - timedelta(minutes=1),
        revoked=False
    )

    assert session.expires_at <= now


def test_active_session():
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    session = AuthSession(
        user_id=1,
        token_hash=hash_token(generate_token()),
        expires_at=now + timedelta(minutes=30),
        revoked=False
    )

    assert session.expires_at > now
    assert not session.revoked


def test_session_revocation():
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    session = AuthSession(
        user_id=1,
        token_hash=hash_token(generate_token()),
        expires_at=now + timedelta(minutes=30),
        revoked=False
    )

    session.revoked = True

    assert session.revoked is True



