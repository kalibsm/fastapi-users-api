from typing import List

from sqlmodel import SQLModel, Field
from enum import Enum
from sqlalchemy import Column, Enum as SAEnum
from sqlalchemy.dialects.postgresql import ARRAY


class Gender(str, Enum):
    MALE = ("male",)
    FEMALE = "female"


class Role(str, Enum):
    ADMIN = "admin"
    USER = "user"


class User(SQLModel, table=True):
    __tablename__ = "users"
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=255)
    first_name: str = Field(max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    last_name: str = Field(max_length=100)
    gender: Gender
    roles: List[Role] = Field(
        default_factory=lambda: [Role.USER],
        sa_column=Column(ARRAY(SAEnum(Role, name="role")), nullable=False),
    )
