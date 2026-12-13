from typing import Annotated

from fastapi import Path
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .security import normalize_email


ResourceId = Annotated[int, Path(ge=1, le=2**63 - 1)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class Login(Input):
    email: str = Field(max_length=300)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        return normalize_email(value)


class Registration(Login):
    password: str = Field(min_length=12, max_length=128)


class Account(BaseModel):
    id: int
    email: str
    role: str


class Session(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Account
