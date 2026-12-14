import os
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import create_database, get_session
from app.models import Base, Todo
from app.schemas import TodoCreate, TodoRead, TodoUpdate


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine, session_factory, connector = create_database()
    app.state.engine = engine
    app.state.session_factory = session_factory
    try:
        Base.metadata.create_all(engine)
        yield
    finally:
        engine.dispose()
        if connector is not None:
            connector.close()


app = FastAPI(title="Todo API", lifespan=lifespan)

origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost,http://127.0.0.1"
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


def database_session(request: Request):
    yield from get_session(request.app.state.session_factory)


SessionDependency = Annotated[Session, Depends(database_session)]


@app.get("/healthz")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
def readiness(request: Request) -> dict[str, str]:
    try:
        with request.app.state.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable.",
        ) from error
    return {"status": "ok"}


@app.get("/todos", response_model=list[TodoRead])
def list_todos(session: SessionDependency) -> list[Todo]:
    return list(session.scalars(select(Todo).order_by(Todo.id)))


@app.post("/todos", response_model=TodoRead, status_code=status.HTTP_201_CREATED)
def create_todo(todo: TodoCreate, session: SessionDependency) -> Todo:
    record = Todo(title=todo.title, done=todo.done)
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


@app.patch("/todos/{todo_id}", response_model=TodoRead)
def update_todo(
    todo_id: int, changes: TodoUpdate, session: SessionDependency
) -> Todo:
    record = session.get(Todo, todo_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found."
        )

    for field, value in changes.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    session.commit()
    session.refresh(record)
    return record


@app.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: int, session: SessionDependency) -> Response:
    record = session.get(Todo, todo_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found."
        )
    session.delete(record)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
