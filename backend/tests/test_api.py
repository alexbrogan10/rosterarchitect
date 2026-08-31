"""API endpoint tests: shape and status-code contracts."""


def test_health_check(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_list_teams(client):
    resp = client.get("/api/teams")
    assert resp.status_code == 200
    teams = resp.json()
    assert len(teams) == 8
    assert {"id", "name", "abbreviation", "conference", "division"} <= set(teams[0])


def test_get_team_404(client):
    resp = client.get("/api/teams/99999")
    assert resp.status_code == 404


def test_team_roster_and_filters(client):
    resp = client.get("/api/teams/1/roster")
    assert resp.status_code == 200
    roster = resp.json()
    assert len(roster) > 40

    resp_qb = client.get("/api/teams/1/roster", params={"position": "QB"})
    assert all(p["position"] == "QB" for p in resp_qb.json())


def test_team_health_endpoint(client):
    resp = client.get("/api/teams/1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert 0 <= body["overall_score"] <= 100
    assert len(body["position_scores"]) == 11


def test_team_forecast_endpoint(client):
    resp = client.get("/api/teams/1/forecast")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["overall_by_year"]) == 4


def test_team_needs_and_alerts(client):
    assert client.get("/api/teams/1/needs").status_code == 200
    assert client.get("/api/teams/1/alerts").status_code == 200


def test_invalid_position_returns_400(client):
    resp = client.get("/api/teams/1/position/NOTAPOSITION")
    assert resp.status_code == 400


def test_list_players_and_search(client):
    resp = client.get("/api/players", params={"team_id": 1, "position": "QB"})
    assert resp.status_code == 200
    assert all(p["position"] == "QB" for p in resp.json())


def test_player_detail_404(client):
    assert client.get("/api/players/999999").status_code == 404


def test_player_projection_shape(client):
    resp = client.get("/api/players/1/projection")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["projections"]) == 3
    assert body["method"] in {"ml_gradient_boosting", "rule_based_aging_curve"}


def test_player_contract_analysis_shape(client):
    resp = client.get("/api/players/1/contract-analysis")
    assert resp.status_code == 200
    body = resp.json()
    for key in ["extend", "draft", "free_agency", "internal"]:
        assert key in body


def test_simulate_sign_does_not_persist(client):
    before = client.get("/api/teams/1/health").json()["overall_score"]
    resp = client.post("/api/simulate/sign", json={
        "team_id": 1, "position": "CB", "projected_score": 90, "contract_years": 3,
        "annual_salary": 15_000_000, "guaranteed_money": 20_000_000, "age": 26,
        "prospect_name": "Test API CB",
    })
    assert resp.status_code == 200
    assert resp.json()["after_roster_score"] >= resp.json()["before_roster_score"]

    after = client.get("/api/teams/1/health").json()["overall_score"]
    assert before == after  # simulation must not persist


def test_simulate_draft(client):
    resp = client.post("/api/simulate/draft", json={
        "team_id": 1, "round": 1, "prospect_position": "WR", "prospect_name": "Test Rookie WR",
        "prospect_grade": 80,
    })
    assert resp.status_code == 200
    assert "cap_impact_current_year" in resp.json()


def test_scenario_compare(client):
    player_id = client.get("/api/teams/1/roster", params={"position": "QB"}).json()[0]["id"]
    resp = client.post("/api/scenarios/compare", json={
        "team_id": 1,
        "scenarios": [
            {"name": "Extend", "action": "EXTEND", "player_id": player_id},
            {"name": "Draft", "action": "DRAFT", "player_id": player_id},
            {"name": "Free Agency", "action": "FREE_AGENCY", "player_id": player_id},
        ],
    })
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["results"]) == 3
    assert body["recommended"] in {s["name"] for s in [{"name": "Extend"}, {"name": "Draft"}, {"name": "Free Agency"}]}
