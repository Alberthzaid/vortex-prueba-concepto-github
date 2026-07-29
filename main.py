from fastapi import FastAPI
from pydantic import BaseModel
import random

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
