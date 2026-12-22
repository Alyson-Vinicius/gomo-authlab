from hashlib import sha256
from secrets import token_urlsafe
from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

# Bound peak RAM from simultaneous password checks in the laboratory VM.
_hash_slots = BoundedSemaphore(2)
_hasher = PasswordHasher(parallelism=1)


def hash_password(password: str) -> str:
    with _hash_slots:
        return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    with _hash_slots:
        try:
            return _hasher.verify(password_hash, password)
        except VerificationError:
            return False


def generate_token() -> str:
    return token_urlsafe(32)


def hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()
