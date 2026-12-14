import logging
import pytest

from adapters.flask_app import create_app
from adapters.memory_repo import InMemoryRecipeRepository
from core import StorageError

SAMPLE = {
    "code": "RX-001",
    "drug_name": "Амоксицилін",
    "dosage_mg": "500,5",
    "quantity": "10",
}


@pytest.fixture
def client():
    app = create_app(InMemoryRecipeRepository())
    return app.test_client()


def test_crud_flow(client):
    # POST -> 201 Created
    r = client.post("/recipes", json=SAMPLE)
    assert r.status_code == 201
    assert r.get_json() == {
        "code": "RX-001",
        "drug_name": "Амоксицилін",
        "dosage_mg": 500.5,
        "quantity": 10,
    }

    # GET list -> 200 OK
    r = client.get("/recipes")
    assert r.status_code == 200
    assert len(r.get_json()) == 1

    # PATCH -> 200 OK (часткове оновлення)
    r = client.patch("/recipes/RX-001", json={"quantity": 25})
    assert r.status_code == 200
    assert r.get_json()["quantity"] == 25
    assert r.get_json()["dosage_mg"] == 500.5

    # PUT -> 200 OK (повна заміна)
    r = client.put("/recipes/RX-001", json={**SAMPLE, "drug_name": "Ібупрофен", "quantity": 5})
    assert r.status_code == 200
    assert r.get_json()["drug_name"] == "Ібупрофен"

    # DELETE -> 204 No Content, потім GET -> 404
    assert client.delete("/recipes/RX-001").status_code == 204
    r = client.get("/recipes/RX-001")
    assert r.status_code == 404
    assert "error" in r.get_json()


def test_validation_error_returns_400_json(client):
    r = client.post("/recipes", json={**SAMPLE, "quantity": "-3"})
    assert r.status_code == 400
    body = r.get_json()
    assert body["field"] == "quantity"
    assert "error" in body


def test_put_missing_field_returns_400(client):
    client.post("/recipes", json=SAMPLE)
    r = client.put("/recipes/RX-001", json={"drug_name": "Тільки назва"})
    assert r.status_code == 400
    assert r.get_json()["field"] == "dosage_mg"


def test_non_json_request_returns_415_json(client):
    r = client.post("/recipes", data="not json")
    assert r.status_code == 415
    assert "error" in r.get_json()


def test_storage_failure_degrades_gracefully_and_logs(caplog):
    class BrokenRepository(InMemoryRecipeRepository):
        def all(self):
            raise StorageError("Диск недоступний")

    client = create_app(BrokenRepository()).test_client()

    with caplog.at_level(logging.ERROR):
        r = client.get("/recipes")

    assert r.status_code == 503
    assert r.get_json() == {"error": "Сховище тимчасово недоступне"}
    assert "Збій сховища" in caplog.text