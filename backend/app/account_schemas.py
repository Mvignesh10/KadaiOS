"""Validated account and business payloads without credential fields in public responses."""

import re
from typing import Annotated

from pydantic import BaseModel, Field, SecretStr, StringConstraints, field_validator

from app.schemas import LanguageCode, ShopResponse

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
ClockTime = Annotated[str, StringConstraints(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")]


class Login(BaseModel):
    mobile: str = Field(max_length=30)
    password: SecretStr = Field(min_length=1, max_length=128)

    @field_validator("mobile")
    @classmethod
    def normalize_mobile(cls, mobile: str) -> str:
        value = re.sub(r"[ ()-]", "", mobile.strip())
        match = re.fullmatch(r"(?:\+91|91|0)?([6-9][0-9]{9})", value)
        if not match:
            raise ValueError("Invalid Indian mobile number")
        return "+91" + match[1]


class Registration(Login):
    owner_name: Name
    password: SecretStr = Field(min_length=8, max_length=128)


class BusinessPreferences(BaseModel):
    preferred_language: LanguageCode
    opens_at: ClockTime | None = None
    closes_at: ClockTime | None = None
    neighbourhood_collaboration: bool = False


class BusinessLanguage(BaseModel):
    preferred_language: LanguageCode


class AccountUser(BaseModel):
    id: int
    owner_name: str


class AccountState(BaseModel):
    user: AccountUser
    profile: ShopResponse | None
    preferences: BusinessPreferences | None


class SessionResponse(AccountState):
    session_token: str | None = None
