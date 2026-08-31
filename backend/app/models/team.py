from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    abbreviation: Mapped[str] = mapped_column(String(8), unique=True, nullable=False)
    conference: Mapped[str] = mapped_column(String(32), nullable=False)
    division: Mapped[str] = mapped_column(String(32), nullable=False)
    cap_space: Mapped[float] = mapped_column(default=0.0)

    players: Mapped[list["Player"]] = relationship(back_populates="team")  # noqa: F821
    draft_picks: Mapped[list["DraftPick"]] = relationship(back_populates="team")  # noqa: F821
    roster_moves: Mapped[list["RosterMove"]] = relationship(back_populates="team")  # noqa: F821
