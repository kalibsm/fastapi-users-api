from contextlib import asynccontextmanager

from fastapi.responses import JSONResponse

from app.core.db import engine
from fastapi import FastAPI, Request
from sqlmodel import SQLModel
from app.core.errors import ConflictError, NotFoundError
from app.users.router import router as users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    yield


app = FastAPI(title="Users API", lifespan=lifespan)


@app.exception_handler(NotFoundError)
def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
def conflict_handler(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


app.include_router(users_router)
