from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import PlayerStatus, Position


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    position: Mapped[str] = mapped_column(String(8), nullable=False)
    age: Mapped[int] = mapped_column(nullable=False)
    experience: Mapped[int] = mapped_column(nullable=False, default=0)
    team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"), nullable=True)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=PlayerStatus.ACTIVE.value
    )
    height_in: Mapped[int | None] = mapped_column(nullable=True)
    weight_lb: Mapped[int | None] = mapped_column(nullable=True)
    college: Mapped[str | None] = mapped_column(String(128), nullable=True)
    draft_year: Mapped[int | None] = mapped_column(nullable=True)
    draft_round: Mapped[int | None] = mapped_column(nullable=True)
    depth_chart_rank: Mapped[int] = mapped_column(default=1)  # 1 = starter

    team: Mapped["Team"] = relationship(back_populates="players")  # noqa: F821
    seasons: Mapped[list["PlayerSeason"]] = relationship(  # noqa: F821
        back_populates="player", cascade="all, delete-orphan"
    )
    contracts: Mapped[list["Contract"]] = relationship(  # noqa: F821
        back_populates="player", cascade="all, delete-orphan"
    )
    projections: Mapped[list["Projection"]] = relationship(  # noqa: F821
        back_populates="player", cascade="all, delete-orphan"
    )

    @property
    def position_group(self) -> str:
        return self.position if self.position in {p.value for p in Position} else "ST"
