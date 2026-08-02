import pytest
import requests
from fastapi.testclient import TestClient
from pydantic import ValidationError
from main import app, UserDTO, _generate_random_user
import main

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


# --- Rick and Morty helpers ---


class FakeResponse:
    def __init__(self, payload=None, raise_error=None):
        self.payload = payload
        self.raise_error = raise_error

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.raise_error is not None:
            raise self.raise_error


def _make_character(name, status, planet):
    return {"name": name, "status": status, "origin": {"name": planet}}


def _make_payload(count):
    return {
        "results": [
            _make_character(f"Character {i}", "Alive", f"Planet {i}")
            for i in range(count)
        ]
    }


# --- Rick and Morty endpoint tests ---


def test_rickandmorty_returns_first_five(monkeypatch):
    def fake_get(url, timeout):
        return FakeResponse(payload=_make_payload(8))

    monkeypatch.setattr(main.requests, "get", fake_get)
    response = client.get("/api/rickandmorty/")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 5
    for item in body:
        assert list(item.keys()) == ["name", "is_alive", "planet"]


def test_rickandmorty_returns_all_when_fewer_than_five(monkeypatch):
    def fake_get(url, timeout):
        return FakeResponse(payload=_make_payload(3))

    monkeypatch.setattr(main.requests, "get", fake_get)
    response = client.get("/api/rickandmorty/")
    assert response.status_code == 200
    assert len(response.json()) == 3


def test_rickandmorty_maps_is_alive_from_status(monkeypatch):
    payload = {
        "results": [
            _make_character("Rick", "Alive", "Earth (C-137)"),
            _make_character("Birdperson", "Dead", "Bird World"),
            _make_character("Evil Morty", "unknown", "Citadel of Ricks"),
        ]
    }

    def fake_get(url, timeout):
        return FakeResponse(payload=payload)

    monkeypatch.setattr(main.requests, "get", fake_get)
    body = client.get("/api/rickandmorty/").json()
    assert body[0]["is_alive"] is True
    assert body[1]["is_alive"] is False
    assert body[2]["is_alive"] is False


def test_rickandmorty_maps_planet_from_origin_name(monkeypatch):
    payload = {
        "results": [
            _make_character("Summer", "Alive", "Earth (Replacement Dimension)"),
            _make_character("Abradolf Lincler", "unknown", "unknown"),
        ]
    }

    def fake_get(url, timeout):
        return FakeResponse(payload=payload)

    monkeypatch.setattr(main.requests, "get", fake_get)
    body = client.get("/api/rickandmorty/").json()
    assert body[0]["planet"] == "Earth (Replacement Dimension)"
    assert body[1]["planet"] == "unknown"


def test_rickandmorty_timeout_returns_502(monkeypatch):
    def fake_get(url, timeout):
        raise requests.Timeout()

    monkeypatch.setattr(main.requests, "get", fake_get)
    response = client.get("/api/rickandmorty/")
    assert response.status_code == 502
    assert response.json()["detail"] == main.UPSTREAM_ERROR_MSG


def test_rickandmorty_http_error_returns_502(monkeypatch):
    def fake_get(url, timeout):
        return FakeResponse(payload=None, raise_error=requests.HTTPError("500 Server Error"))

    monkeypatch.setattr(main.requests, "get", fake_get)
    response = client.get("/api/rickandmorty/")
    assert response.status_code == 502
    assert response.json()["detail"] == main.UPSTREAM_ERROR_MSG


def test_rickandmorty_connection_error_returns_502(monkeypatch):
    def fake_get(url, timeout):
        raise requests.ConnectionError()

    monkeypatch.setattr(main.requests, "get", fake_get)
    response = client.get("/api/rickandmorty/")
    assert response.status_code == 502
    assert response.json()["detail"] == main.UPSTREAM_ERROR_MSG


def test_rickandmorty_missing_results_returns_502(monkeypatch):
    def fake_get(url, timeout):
        return FakeResponse(payload={"foo": "bar"})

    monkeypatch.setattr(main.requests, "get", fake_get)
    response = client.get("/api/rickandmorty/")
    assert response.status_code == 502
    assert response.json()["detail"] == main.UPSTREAM_ERROR_MSG


def test_rickandmorty_character_missing_fields_returns_502(monkeypatch):
    payload = {
        "results": [
            {"name": "Rick", "status": "Alive"},
            {"status": "Dead", "origin": {"name": "Bird World"}},
        ]
    }

    def fake_get(url, timeout):
        return FakeResponse(payload=payload)

    monkeypatch.setattr(main.requests, "get", fake_get)
    response = client.get("/api/rickandmorty/")
    assert response.status_code == 502
    assert response.json()["detail"] == main.UPSTREAM_ERROR_MSG
