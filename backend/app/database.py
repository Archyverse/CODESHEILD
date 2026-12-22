"""Persistence is deliberately small: SQLite JSON documents with indexed ownership.

Only snippets are retained after a scan; complete source lives in temporary scan storage.
SQLAlchemy owns all persistence, and foreign keys cascade project deletion.
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import JSON, ForeignKey, String, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .config import DATA


def now():
    return datetime.now(UTC).isoformat()


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)


class Scan(Base):
    __tablename__ = "scans"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    data: Mapped[dict] = mapped_column(JSON)


class Finding(Base):
    __tablename__ = "findings"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), index=True)
    data: Mapped[dict] = mapped_column(JSON)


class Note(Base):
    __tablename__ = "notes"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    finding_id: Mapped[str] = mapped_column(ForeignKey("findings.id", ondelete="CASCADE"), index=True)
    data: Mapped[dict] = mapped_column(JSON)


engine = create_engine(f"sqlite:///{DATA / 'codeshield.db'}", connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def configure_sqlite(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=5000")


Session = sessionmaker(engine)


def initialize():
    Base.metadata.create_all(engine)


def create(cls, data, **owner):
    ident = str(uuid4())
    value = {"id": ident, "created_at": now(), **owner, **data}
    with Session.begin() as session:
        session.add(cls(id=ident, data=value, **owner))
    return value


def get(cls, ident):
    with Session() as session:
        obj = session.get(cls, ident)
        return obj.data if obj else None


def listing(cls, **filters):
    with Session() as session:
        query = select(cls)
        for key, value in filters.items():
            query = query.where(getattr(cls, key) == value)
        return sorted(
            [item.data for item in session.scalars(query)], key=lambda item: item["created_at"], reverse=True
        )


def update(cls, ident, patch):
    with Session.begin() as session:
        obj = session.get(cls, ident)
        if obj is None:
            return None
        obj.data = {**obj.data, **patch, "updated_at": now()}
        return obj.data


def delete(cls, ident):
    with Session.begin() as session:
        obj = session.get(cls, ident)
        if obj:
            session.delete(obj)
