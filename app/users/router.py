from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.core.db import get_session
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserRead, UserUpdate
from app.users.service import UserService

router = APIRouter(prefix="/users", tags=["users"])

SessionDep = Annotated[Session, Depends(get_session)]


def get_user_service(session: SessionDep) -> UserService:
    return UserService(UserRepository(session))


UserServiceDep = Annotated[UserService, Depends(get_user_service)]


# def get_user_service(session: Session = Depends(get_session)) -> UserService:
#     repo = UserRepository(session)
#     return UserService(repo)


@router.post("/", response_model=UserRead, status_code=201)
def create_user(data: UserCreate, service: UserServiceDep) -> UserRead:
    return service.create(data)


@router.get("/", response_model=list[UserRead])
def list_users(
    service: UserServiceDep,
    offset: int = 0,
    limit: int = Query(default=10, le=100),
) -> list[UserRead]:
    return service.list(offset, limit)


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: int, service: UserServiceDep) -> UserRead:
    return service.get_by_id(user_id)


@router.patch("/{user_id}", response_model=UserRead)
def update_user(user_id: int, data: UserUpdate, service: UserServiceDep) -> UserRead:
    return service.update(user_id, data)


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, service: UserServiceDep) -> None:
    service.delete(user_id)
