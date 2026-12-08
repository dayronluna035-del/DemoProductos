"""Fixtures compartidas por todas las suites de prueba."""
import pytest

from backend import DemoProductosApp
from backend.repositories import InMemoryProductRepository
from backend.seed import CATEGORIES, SEED_PRODUCTS
from backend.validators import ProductValidator

VALID_CREDENTIALS = {"username": "admin", "password": "admin123"}


@pytest.fixture
def valid_payload():
    return {
        "name": "Micrófono Stellar",
        "category": "Audio",
        "price": 75.5,
        "stock": 9,
        "description": "Micrófono de condensador USB.",
        "emoji": "🎤",
    }


@pytest.fixture
def validator():
    return ProductValidator(CATEGORIES)


@pytest.fixture
def repo():
    return InMemoryProductRepository(SEED_PRODUCTS)


@pytest.fixture
def app():
    """Instancia nueva por prueba: no comparte sesiones entre pruebas."""
    flask_app = DemoProductosApp().flask
    flask_app.config.update(TESTING=True)
    return flask_app


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username="admin", password="admin123"):
    return client.post("/api/login", json={"username": username, "password": password})


@pytest.fixture
def auth_headers(client):
    token = login(client).get_json()["token"]
    return {"Authorization": f"Bearer {token}"}
