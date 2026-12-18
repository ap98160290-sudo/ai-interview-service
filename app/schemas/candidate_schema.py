import re
from typing import Literal
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator,
    
)


class CandidateCreate(BaseModel):

    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        examples=["xxxxxxx"]
    )

    position :str

    email: EmailStr = Field(
        ...,
        examples=["xxxxx@gmail.com"]
    )

    language:Literal['en','hi' , 'ar']="en"

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    # Name Validation

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str):

        value = " ".join(value.strip().split())

        pattern = r"^[A-Za-z]+(?:[ '-][A-Za-z]+)*$"

        if not re.fullmatch(pattern, value):
            raise ValueError(
                "Name can contain only letters, spaces, hyphens (-), and apostrophes (')."
            )

        return value

    # Email Validation

    @field_validator("email")
    @classmethod
    def validate_email(cls, email: EmailStr):

        email = str(email).lower()

        username, domain = email.split("@")

        # Minimum username length
        if len(username) < 4:
            raise ValueError(
                "Email username must contain at least 4 characters."
            )

        # Reject generic usernames
        blocked_usernames = {
            "abc",
            "test",
            "user",
            "admin",
            "demo",
            "sample",
            "example",
            "guest",
            "root",
            "temp"
        }

        if username in blocked_usernames:
            raise ValueError(
                "Please use your personal email address."
            )

        # Reject example domains
        blocked_domains = {
            "example.com",
            "example.org",
            "example.net",
            "test.com",
            "domain.com"
        }

        if domain in blocked_domains:
            raise ValueError(
                "Please provide a valid email domain."
            )

        # Reject disposable domains
        disposable_domains = {
            "mailinator.com",
            "10minutemail.com",
            "guerrillamail.com",
            "tempmail.com",
            "temp-mail.org"
        }

        if domain in disposable_domains:
            raise ValueError(
                "Disposable email addresses are not allowed."
            )

        return email