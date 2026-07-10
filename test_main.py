from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_get_root_returns_hola_mundo():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "hola mundo"}


def test_get_root_returns_json():
    response = client.get("/")
    assert response.headers["content-type"] == "application/json"
