import os
from collections.abc import Iterator

from google.cloud.sql.connector import Connector, IPTypes
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def create_database() -> tuple[Engine, sessionmaker[Session], Connector | None]:
    instance_connection_name = os.getenv("INSTANCE_CONNECTION_NAME")
    if instance_connection_name:
        required = ("DB_USER", "DB_PASS", "DB_NAME")
        missing = [name for name in required if not os.getenv(name)]
        if missing:
            raise RuntimeError(
                "Missing required Cloud SQL environment variables: "
                + ", ".join(missing)
            )

        connector = Connector()
        ip_type = (
            IPTypes.PRIVATE
            if os.getenv("PRIVATE_IP", "").lower() == "true"
            else IPTypes.PUBLIC
        )

        def get_connection():
            return connector.connect(
                instance_connection_name,
                "pg8000",
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASS"],
                db=os.environ["DB_NAME"],
                ip_type=ip_type,
            )

        engine = create_engine(
            "postgresql+pg8000://",
            creator=get_connection,
            pool_pre_ping=True,
        )
        return engine, sessionmaker(bind=engine), connector

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "Set DATABASE_URL or INSTANCE_CONNECTION_NAME to configure the database."
        )
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://", "postgresql+psycopg://", 1
        )

    engine = create_engine(database_url, pool_pre_ping=True)
    return engine, sessionmaker(bind=engine), None


def get_session(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    with session_factory() as session:
        yield session
