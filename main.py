from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import random
import requests

app = FastAPI()

# --- User DTO ---


class UserDTO(BaseModel):
    name: str
    age: int
    phone: str


# --- Random user generator ---

FIRST_NAMES = [
    "Alice", "Bob", "Charlie", "Diana", "Eve", "Frank",
    "Grace", "Henry", "Ivy", "Jack",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones",
    "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
]


def _generate_random_user() -> UserDTO:
    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    age = random.randint(18, 90)
    phone = f"+1-555-{random.randint(100, 999):03d}-{random.randint(1000, 9999):04d}"
    return UserDTO(name=name, age=age, phone=phone)


# --- Routes ---


@app.get("/")
def read_root():
    return {"message": "hola mundo"}


@app.get("/api/users/random/")
def read_random_user():
    user = _generate_random_user()
    return {"name": user.name}


# --- Rick and Morty DTO ---

API_URL = "https://rickandmortyapi.com/api/character"
UPSTREAM_ERROR_MSG = "Failed to fetch characters from the Rick and Morty API"


class CharacterDTO(BaseModel):
    name: str
    is_alive: bool
    planet: str


def _fetch_characters() -> list[dict]:
    try:
        resp = requests.get(API_URL, timeout=5)
        resp.raise_for_status()
        payload = resp.json()
    except requests.RequestException:
        raise HTTPException(status_code=502, detail=UPSTREAM_ERROR_MSG)
    try:
        results = payload["results"]
    except (KeyError, TypeError):
        raise HTTPException(status_code=502, detail=UPSTREAM_ERROR_MSG)
    return results


def _map_character(raw: dict) -> CharacterDTO:
    try:
        name = raw["name"]
        is_alive = raw["status"] == "Alive"
        planet = raw["origin"]["name"]
    except KeyError:
        raise HTTPException(status_code=502, detail=UPSTREAM_ERROR_MSG)
    return CharacterDTO(name=name, is_alive=is_alive, planet=planet)


@app.get("/api/rickandmorty/")
def read_rickandmorty():
    # First 5 depends on the API's default result ordering, not a documented contract.
    return [_map_character(c) for c in _fetch_characters()[:5]]
