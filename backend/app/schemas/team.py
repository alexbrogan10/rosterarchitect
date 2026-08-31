from pydantic import BaseModel, ConfigDict


class TeamBase(BaseModel):
    name: str
    abbreviation: str
    conference: str
    division: str
    cap_space: float = 0.0


class TeamCreate(TeamBase):
    pass


class TeamOut(TeamBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
