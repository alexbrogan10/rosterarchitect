from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PlayerSeason(Base):
    """A single season's statistical record for a player."""

    __tablename__ = "player_seasons"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    season: Mapped[int] = mapped_column(nullable=False)
    games_played: Mapped[int] = mapped_column(default=0)
    performance_metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    overall_performance_score: Mapped[float] = mapped_column(default=0.0)

    player: Mapped["Player"] = relationship(back_populates="seasons")  # noqa: F821
