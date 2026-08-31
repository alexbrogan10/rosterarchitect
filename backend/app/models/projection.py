from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Projection(Base):
    """A saved (or on-the-fly cached) future-performance projection for a player."""

    __tablename__ = "projections"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    projection_year: Mapped[int] = mapped_column(nullable=False)
    projected_performance: Mapped[float] = mapped_column(nullable=False)
    confidence_score: Mapped[float] = mapped_column(nullable=False, default=0.5)

    player: Mapped["Player"] = relationship(back_populates="projections")  # noqa: F821
