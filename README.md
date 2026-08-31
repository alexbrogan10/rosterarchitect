# 🏈 Roster Architect

**NFL Front Office Decision Intelligence**

Roster Architect is a full-stack analytics platform for simulating NFL roster construction decisions — the kind of tool a front office analyst might use to evaluate roster health, forecast future needs, and compare extend/replace strategies. It's an independent portfolio project demonstrating full-stack development, applied data analytics, and predictive modeling on sports data.

> **Disclaimer:** Roster Architect is an independent analytics and portfolio project. It is not affiliated with, endorsed by, or associated with the National Football League or any NFL team. All analytics and projections are estimates generated from available data and should not be considered professional football operations advice. All teams and players in the bundled sample dataset are entirely fictional, procedurally generated data — not real people or organizations.

---

## Features

- **Executive Dashboard** — Overall Roster Health Score (0-100) and color-coded scores for all 11 position groups.
- **Roster Health Analyzer** — Per-position breakdown of Starter Strength, Depth, Age Risk, Contract Risk, and Future Stability, with plain-language explanations for every score.
- **Future Roster Forecasting** — Projects roster health 0-3 seasons out as contracts expire and players age, with auto-generated insights.
- **Player Profiles** — Player Value Score, season-by-season stats, and an interactive career projection chart with confidence levels.
- **Player Aging & Decline Predictor** — A hybrid rule-based + machine-learning model (position-specific aging curves corrected by a gradient-boosted regressor) projects future performance, clearly labeled as an estimate.
- **Contract Decision Engine** — Transparent Extend vs. Replace (Draft / Free Agency / Internal) comparison with a rules-based recommendation and stated reasoning.
- **Roster Move Simulator** — Simulate a free-agent signing, trade, or draft pick and see the projected impact on roster score and cap — nothing is persisted.
- **Organizational Needs Forecast** — Ranks future (not just current) positional needs with the specific reasons driving each one.
- **Roster Alerts** — Automatically generated Critical / Aging / Depth / Opportunity alerts.
- **Scenario Comparison** — Side-by-side comparison of roster-building strategies with a recommended path.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Database | PostgreSQL |
| Data Analysis | Pandas, NumPy |
| Machine Learning | scikit-learn (Gradient Boosting) |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Charts | Recharts |
| Testing | pytest |
| Deployment | Docker, docker-compose |

## Architecture

```
roster-architect/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app + router registration
│   │   ├── database.py        # SQLAlchemy engine/session
│   │   ├── config.py          # Env-driven settings
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── api/                # REST endpoints (teams, players, simulate, scenarios, meta)
│   │   ├── analytics/          # roster_health, player_value, position_analysis,
│   │   │                       # future_needs, alerts, contract_decision
│   │   ├── ml/                  # train_models.py, projections.py
│   │   ├── ingestion/           # CSV validation + load pipeline
│   │   └── simulation/          # roster/trade/contract simulators, scenario comparison
│   ├── tests/                   # pytest suite
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/               # 8 pages (Dashboard, Roster, Position Analysis, ...)
│   │   ├── components/          # Layout, Card, StatusBadge, ScoreRing, ...
│   │   ├── services/            # API client
│   │   ├── context/              # Selected-team context
│   │   └── types/                # TypeScript types mirroring backend schemas
│   └── Dockerfile
├── data/
│   ├── raw/                     # Bundled synthetic sample data (CSV)
│   └── processed/               # Cleaned/validated output of the ingestion pipeline
├── models/                      # Persisted trained ML model (not committed; generated on first run)
├── scripts/                     # generate_sample_data.py, ingest_data.py, train_models.py
├── docker/                      # Dockerfile support files (entrypoint, nginx config)
└── docker-compose.yml
```

### How a score is built (explainability)

Every headline number in Roster Architect is traceable to a stated formula, not a black box:

1. **Player Value Score** = weighted blend of recent performance, age-curve fit, positional market value, durability, and a rule-based future-outlook proxy.
2. **Position Health Score** = weighted blend of Starter Strength, Depth, Age Risk, Contract Risk, and Future Stability — each computed from the actual roster and contract data for that team.
3. **Overall Roster Health Score** = the 11 position scores, weighted by relative positional value (a QB room matters more to the overall grade than a special-teams room).
4. **Future forecasts** assume a "no further roster moves" baseline: contracts run out on schedule, players age along their position's curve, and any resulting gap is surfaced as a need — this assumption is stated in the UI, not hidden.
5. **Player projections** start from a transparent position-specific aging curve and apply a small ML correction (see below) — never presented as guaranteed.

### Machine learning, honestly

The projection model is intentionally modest: a single `GradientBoostingRegressor` (scikit-learn) trained to predict the **residual** between a player's actual next-season performance and what a simple aging-curve formula alone would have predicted. This means:

- The rule-based aging curve is the baseline; ML only has to learn the part the curve misses.
- It works with a few hundred sample players instead of needing a huge dataset.
- You can always see how much value the model is actually adding — on the bundled sample data it roughly **triples** the accuracy of the aging-curve-only baseline (MAE ≈ 0.6 vs. ≈ 1.8 points), reported in `models/player_projection_metrics.json` after training.
- If no trained model is present, the API transparently falls back to the pure aging-curve rule (`method: "rule_based_aging_curve"` in the API response) rather than failing.

Models are trained offline via `scripts/train_models.py` and loaded from disk — never retrained on API startup.

## Data

Roster Architect ships with a **fully synthetic, procedurally generated** dataset (`scripts/generate_sample_data.py`, seeded for reproducibility): 8 fictional teams, ~53-player rosters built from realistic positional distributions, multi-season stat histories driven by position-specific aging curves, contracts, and future draft picks. No real player, contract, or team data is used or scraped.

The ingestion pipeline (`backend/app/ingestion/`) validates everything before it reaches the database:

- Missing required fields → dropped, logged
- Invalid position codes → dropped, logged
- Duplicate players/teams → de-duplicated
- Out-of-range values (ages, games played, scores) → clipped
- Orphaned foreign keys (unknown team/player references) → nulled or dropped
- Invalid contract/draft-pick data → reset to safe defaults or dropped

To use your own data instead, replace the CSVs in `data/raw/` (same schema as generated — see `scripts/generate_sample_data.py` for the exact columns) and run `python scripts/ingest_data.py`.

## Getting Started

### Option A: Docker (recommended)

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000 (docs at `/docs`)

The backend container automatically loads and validates the sample data and trains the ML model on first boot (the trained model is cached in a volume, so it isn't retrained on every restart).

### Option B: Local development

**Backend**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Point at a local PostgreSQL instance
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/rosteriq"

python ../scripts/generate_sample_data.py   # (re)generate data/raw/*.csv
python ../scripts/ingest_data.py            # validate + load into Postgres
python ../scripts/train_models.py           # train the projection model

uvicorn app.main:app --reload --port 8000
```

**Frontend**

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` requests to `http://localhost:8000` in dev (see `frontend/vite.config.ts`).

### Running tests

```bash
cd backend
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/rosteriq_test"
python -m pytest
```

Tests spin up their own seeded database (see `backend/tests/conftest.py`) and cover analytics calculations (reproducibility, score ranges, status thresholds), CSV validators, and API endpoint contracts.

## API Overview

| Endpoint | Description |
|---|---|
| `GET /api/teams` | List teams |
| `GET /api/teams/{id}/roster` | Full roster (filterable by position/age/search) |
| `GET /api/teams/{id}/health` | Overall Roster Health Score + position scores |
| `GET /api/teams/{id}/position/{position}` | Detailed position breakdown |
| `GET /api/teams/{id}/forecast` | 0-3 year roster forecast |
| `GET /api/teams/{id}/needs` | Organizational Needs Forecast |
| `GET /api/teams/{id}/alerts` | Roster Alerts |
| `GET /api/players/{id}` | Player detail |
| `GET /api/players/{id}/projection` | Career performance projection |
| `GET /api/players/{id}/contract-analysis` | Extend vs. Replace analysis |
| `POST /api/simulate/sign` \| `/trade` \| `/draft` \| `/extend` | Roster move simulations |
| `POST /api/scenarios/compare` | Compare roster-building strategies |

Full interactive documentation is available at `/docs` (Swagger UI) once the backend is running.

## Screenshots

_Add screenshots of the Dashboard, Forecast, and Contract Decision pages here once deployed._

## Deployment Notes

The app is structured for straightforward deployment to any container-friendly platform (AWS ECS/Fargate, Azure Container Apps, Fly.io, Render, etc.): three independently buildable images (Postgres — or a managed equivalent — backend, frontend), configured entirely through environment variables, with no secrets baked into the images.

## License

MIT — see [LICENSE](LICENSE).
