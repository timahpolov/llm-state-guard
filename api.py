import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from world_state import CanonError, apply_scene

app = FastAPI(
    title="Mythos & Canon Engine API",
    description="Deterministic neuro-symbolic state validator (Canon Guard) for LLM-driven games and interactive fiction.",
    version="2.0.0",
)

DEMO_WORLD_PATH = Path(__file__).parent / "citadel_demo.json"

DEFAULT_DEMO_WORLD: dict[str, Any] = {
    "step": 0,
    "history": [],
    "locations": {
        "citadel": {"name": "Iron Citadel", "connected_to": ["port"]},
        "port": {"name": "Old Harbor", "connected_to": ["citadel", "crypt"]},
        "crypt": {"name": "Sunken Crypt", "connected_to": ["port"]},
    },
    "characters": {
        "aldric": {
            "name": "Lord Aldric",
            "location": "citadel",
            "status": "alive",
            "known_facts": [],
        },
        "mira": {
            "name": "Captain Mira",
            "location": "port",
            "status": "alive",
            "known_facts": ["secret_passage"],
        },
    },
    "items": {
        "royal_seal": {"name": "Royal Seal", "location": "citadel", "owner": None},
        "ancient_tome": {"name": "Ancient Tome", "location": "crypt", "owner": None},
    },
}


class ValidateSceneRequest(BaseModel):
    state: dict[str, Any] = Field(
        ..., description="Current world state graph (locations, characters, items)"
    )
    events: list[dict[str, Any]] = Field(
        ..., description="List of discrete world mutations proposed by the LLM"
    )


class ValidateSceneResponse(BaseModel):
    valid: bool
    updated_state: dict[str, Any]
    applied_events_count: int


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "engine": "Canon Guard v2.0"}


@app.get("/demo-world", tags=["World State"])
def get_demo_world() -> dict[str, Any]:
    if DEMO_WORLD_PATH.exists():
        with DEMO_WORLD_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_DEMO_WORLD


@app.post("/validate-scene", response_model=ValidateSceneResponse, tags=["Canon Guard"])
def validate_scene(payload: ValidateSceneRequest) -> ValidateSceneResponse:
    try:
        new_state = apply_scene(payload.state, payload.events)
        return ValidateSceneResponse(
            valid=True,
            updated_state=new_state,
            applied_events_count=len(payload.events),
        )
    except CanonError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "valid": False,
                "error_type": "CanonError",
                "message": str(exc),
            },
        ) from exc
