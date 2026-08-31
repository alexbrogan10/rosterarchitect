from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import ContractStatus


class Contract(Base):
    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False)
    start_year: Mapped[int] = mapped_column(nullable=False)
    end_year: Mapped[int] = mapped_column(nullable=False)
    annual_salary: Mapped[float] = mapped_column(nullable=False)
    guaranteed_money: Mapped[float] = mapped_column(default=0.0)
    contract_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=ContractStatus.ACTIVE.value
    )

    player: Mapped["Player"] = relationship(back_populates="contracts")  # noqa: F821
