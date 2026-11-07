from enum import Enum
from typing import List
from uuid import UUID, uuid4

from pydantic import BaseModel


class Gender(str, Enum):
    male = ("male",)
    female = "female"


class Role(str, Enum):
    admin = ("admin",)
    user_p = "user_p"
    user_s = "user_s"


class User(BaseModel):
    id: str[UUID] = (uuid4(),)
    first_name: str
    last_name: str
    middle_name: str | None
    gender: str[Gender]
    role: List[Role]
