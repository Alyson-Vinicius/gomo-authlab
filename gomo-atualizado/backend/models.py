
from sqlalchemy import (
    Column, Integer, String, Boolean,
    DateTime, func
)

from .database import Base
from sqlalchemy import ForeignKey


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    token_hash = Column(
        String(64),
        unique=True,
        nullable=False,
        index=True
    )

    created_at = Column(
        DateTime,
        server_default=func.now()
    )

    expires_at = Column(
        DateTime,
        nullable=False
    )

    revoked = Column(
        Boolean,
        default=False,
        nullable=False
    )



class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    username = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )

    email = Column(
        String(255),
        unique=True,
        nullable=False
    )

    password_hash = Column(
        String(255),
        nullable=False
    )

    recovery_hash = Column(String(64), nullable=True)

    is_active = Column(Boolean, default=True)

    failed_attempts = Column(Integer, default=0)

    locked_until = Column(DateTime, nullable=True)

    created_at = Column(
        DateTime,
        server_default=func.now()
    )
