from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DraftPick(Base):
    __tablename__ = "draft_picks"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    year: Mapped[int] = mapped_column(nullable=False)
    round: Mapped[int] = mapped_column(nullable=False)
    pick_number: Mapped[int | None] = mapped_column(nullable=True)
    used: Mapped[bool] = mapped_column(default=False)
    prospect_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    prospect_position: Mapped[str | None] = mapped_column(String(8), nullable=True)

    team: Mapped["Team"] = relationship(back_populates="draft_picks")  # noqa: F821
