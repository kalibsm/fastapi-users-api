from enum import Enum

from sqlalchemy import Column
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import ARRAY
from sqlmodel import Field, SQLModel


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
    roles: list[Role] = Field(
        default_factory=lambda: [Role.USER],
        sa_column=Column(ARRAY(SAEnum(Role, name="role")), nullable=False),
    )
