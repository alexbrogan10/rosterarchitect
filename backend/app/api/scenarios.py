from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.simulation import ScenarioCompareOut, ScenarioCompareRequest
from app.simulation.scenario_comparison import compare_scenarios

router = APIRouter(prefix="/api/scenarios", tags=["scenarios"])


@router.post("/compare", response_model=ScenarioCompareOut)
def compare(request: ScenarioCompareRequest, db: Session = Depends(get_db)):
    return compare_scenarios(db, request)
