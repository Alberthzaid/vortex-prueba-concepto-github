import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from main import app, UserDTO, _generate_random_user

client = TestClient(app)


def test_get_root_returns_hola_mundo():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "hola mundo"}


def test_get_root_returns_json():
    response = client.get("/")
    assert response.headers["content-type"] == "application/json"


# --- DTO validation tests ---


def test_dto_accepts_valid_data():
    user = UserDTO(name="Alice Smith", age=30, phone="+1-555-123-4567")
    assert user.name == "Alice Smith"
    assert user.age == 30
    assert user.phone == "+1-555-123-4567"


def test_dto_rejects_invalid_name_type():
    with pytest.raises(ValidationError):
        UserDTO(name=123, age=30, phone="+1-555-123-4567")


# --- Generator tests ---


def test_generator_returns_populated_dto():
    user = _generate_random_user()
    assert isinstance(user, UserDTO)
    assert isinstance(user.name, str) and len(user.name) > 0
    assert isinstance(user.age, int) and 18 <= user.age <= 90
    assert isinstance(user.phone, str) and len(user.phone) > 0


def test_generator_is_non_deterministic():
    names = {_generate_random_user().name for _ in range(3)}
    assert len(names) > 1, "Generator should produce different names across calls"


# --- Endpoint integration tests ---


def test_random_user_endpoint_returns_200():
    response = client.get("/api/users/random/")
    assert response.status_code == 200


def test_random_user_endpoint_has_name_key():
    response = client.get("/api/users/random/")
    body = response.json()
    assert "name" in body
    assert isinstance(body["name"], str)
    assert len(body["name"]) > 0


def test_random_user_endpoint_returns_name_only():
    response = client.get("/api/users/random/")
    assert list(response.json().keys()) == ["name"]
