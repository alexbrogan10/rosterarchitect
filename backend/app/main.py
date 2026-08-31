"""Roster Architect FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import meta, players, scenarios, simulate, teams
from app.config import settings

app = FastAPI(
    title="Roster Architect API",
    description="NFL Front Office Decision Intelligence — roster analytics, forecasting, and simulation.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(teams.router)
app.include_router(players.router)
app.include_router(simulate.router)
app.include_router(scenarios.router)
app.include_router(meta.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": "Roster Architect"}
