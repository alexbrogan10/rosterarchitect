from fastapi import APIRouter

from app.models.enums import POSITION_GROUPS, POSITION_LABELS

router = APIRouter(prefix="/api/meta", tags=["meta"])


@router.get("/positions")
def get_positions():
    return [{"code": code, "label": POSITION_LABELS[code]} for code in POSITION_GROUPS]
