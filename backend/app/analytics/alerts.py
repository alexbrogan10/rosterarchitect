"""Roster Alerts System: automatically-generated, rule-based alerts
surfaced on the Executive Dashboard.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.analytics.aging_curves import years_past_peak
from app.analytics.position_analysis import PositionHealthResult, compute_position_health
from app.models.enums import POSITION_GROUPS, POSITION_LABELS


@dataclass
class Alert:
    id: str
    level: str
    icon: str
    title: str
    message: str
    position: str | None = None


def generate_alerts(db: Session, team_id: int) -> list[Alert]:
    alerts: list[Alert] = []
    positions: dict[str, PositionHealthResult] = {
        pos: compute_position_health(db, team_id, pos) for pos in POSITION_GROUPS
    }

    for pos, health in positions.items():
        label = POSITION_LABELS.get(pos, pos)
        starters = [s for s in health.players_scored if s.is_starter]

        expiring_starters = [
            s for s in starters
            if any(c.contract_status in {"EXPIRING", "FRANCHISE_TAG"} for c in s.player.contracts)
        ]
        if len(expiring_starters) >= 2:
            names = ", ".join(s.player.name for s in expiring_starters[:3])
            alerts.append(Alert(
                id=f"critical-{pos}-contracts", level="CRITICAL", icon="🔴",
                title=f"{label} contract cliff",
                message=f"{len(expiring_starters)} starting {label.lower()}s may hit free agency "
                        f"this offseason: {names}.",
                position=pos,
            ))

        aging_starters = [s for s in starters if years_past_peak(s.player.age, pos) >= 3]
        if starters and len(aging_starters) / len(starters) >= 0.5:
            alerts.append(Alert(
                id=f"aging-{pos}", level="AGING", icon="🟠",
                title=f"{label} age profile",
                message=f"The {label.lower()} room has an above-average age profile "
                        f"({len(aging_starters)} of {len(starters)} starters past their prime).",
                position=pos,
            ))

        if health.depth < 50:
            alerts.append(Alert(
                id=f"depth-{pos}", level="DEPTH", icon="🟡",
                title=f"{label} depth",
                message=f"{label} depth ({health.depth:.0f}/100) is significantly below a healthy roster standard.",
                position=pos,
            ))

        depth_players = [s for s in health.players_scored if not s.is_starter]
        young_strong_depth = [s for s in depth_players if s.value_score >= 65 and s.player.age <= 25]
        old_expensive_starter = [
            s for s in starters
            if years_past_peak(s.player.age, pos) >= 2
            and any(c.annual_salary >= 8_000_000 for c in s.player.contracts)
        ]
        if young_strong_depth and old_expensive_starter:
            alerts.append(Alert(
                id=f"opportunity-{pos}", level="OPPORTUNITY", icon="🟢",
                title=f"{label} trade opportunity",
                message=f"Strong young depth at {label.lower()} could allow "
                        f"{old_expensive_starter[0].player.name} to be traded or released for cap relief.",
                position=pos,
            ))

    severity_order = {"CRITICAL": 0, "AGING": 1, "DEPTH": 2, "OPPORTUNITY": 3}
    alerts.sort(key=lambda a: severity_order.get(a.level, 9))
    return alerts
