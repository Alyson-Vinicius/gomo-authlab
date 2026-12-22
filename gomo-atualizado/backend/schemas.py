from typing import Annotated
from pydantic import BaseModel, Field, StringConstraints, field_validator


class UserLogin(BaseModel):
    username: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$"
    )]
    password: str = Field(min_length=1, max_length=128)


class NewPassword(UserLogin):
    password: str = Field(min_length=15, max_length=128)

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        text = value.strip().casefold()
        if len(text) < 15 or len(set(text)) < 4 or text in {
            "123456789012345", "1234567890123456", "12345678901234567890",
            "abcdefghijklmnopqrstuvwxyz", "passwordpassword", "qwertyuiopasdfgh",
        }:
            raise ValueError("weak_password")
        return value


class UserRegister(NewPassword):
    email: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=5, max_length=255,
        pattern=r"^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$"
    )]


class Recovery(NewPassword):
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
