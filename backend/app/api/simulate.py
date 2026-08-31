from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.simulation import DraftRequest, ExtendRequest, SignRequest, SimulationImpactOut, TradeRequest
from app.simulation.contract_simulator import simulate_extend
from app.simulation.roster_simulator import simulate_draft, simulate_sign
from app.simulation.trade_simulator import simulate_trade

router = APIRouter(prefix="/api/simulate", tags=["simulation"])


@router.post("/sign", response_model=SimulationImpactOut)
def sign(request: SignRequest, db: Session = Depends(get_db)):
    return simulate_sign(db, request)


@router.post("/trade", response_model=SimulationImpactOut)
def trade(request: TradeRequest, db: Session = Depends(get_db)):
    return simulate_trade(db, request)


@router.post("/draft", response_model=SimulationImpactOut)
def draft(request: DraftRequest, db: Session = Depends(get_db)):
    return simulate_draft(db, request)


@router.post("/extend", response_model=SimulationImpactOut)
def extend(request: ExtendRequest, db: Session = Depends(get_db)):
    try:
        return simulate_extend(db, request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
