from dataclasses import dataclass

from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, ForeignKey, Integer
from sqlalchemy.orm import (
    Mapped,
    Session,
    declarative_base,
    mapped_column,
    relationship,
)

Base = declarative_base()
N_EMBEDDINGS = 512


class Clipart(Base):
    __tablename__ = "cliparts"
    clipart_id: Mapped[int] = mapped_column(primary_key=True)
    path: Mapped[str] = mapped_column()
    name: Mapped[str] = mapped_column()
    embedding: Mapped[Vector | None] = mapped_column(Vector(N_EMBEDDINGS))
    img_embedding: Mapped[Vector] = mapped_column(Vector(N_EMBEDDINGS))
    text_embedding: Mapped[Vector] = mapped_column(Vector(N_EMBEDDINGS))
    avg_embedding: Mapped[Vector] = mapped_column(Vector(N_EMBEDDINGS))

    parent_path_part_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("path_parts.path_part_id"),
    )
    parent_path_part: Mapped["PathPart"] = relationship(
        "PathPart",
        back_populates="cliparts",
        primaryjoin="Clipart.parent_path_part_id == PathPart.path_part_id",
    )


class PathPart(Base):
    __tablename__ = "path_parts"
    path_part_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()

    parent_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("path_parts.path_part_id"), nullable=True
    )

    parent: Mapped["PathPart"] = relationship(
        "PathPart", back_populates="children", remote_side="PathPart.path_part_id"
    )
    children: Mapped[list["PathPart"]] = relationship(
        "PathPart", back_populates="parent", remote_side="PathPart.parent_id"
    )

    cliparts: Mapped[list[Clipart]] = relationship(
        "Clipart",
        back_populates="parent_path_part",
    )


def build_path(session: Session, path: str) -> PathPart:
    parts = path.split("/")
    parent = None
    for part in parts:
        existing_part = (
            session.query(PathPart)
            .filter_by(name=part, parent_id=parent.path_part_id if parent else None)
            .first()
        )
        if existing_part:
            parent = existing_part
        else:
            new_part = PathPart(name=part, parent=parent)
            session.add(new_part)
            session.commit()
            parent = new_part
    return parent


@dataclass
class ClipartData:
    path: str
    name: str
    clipart_id: int
