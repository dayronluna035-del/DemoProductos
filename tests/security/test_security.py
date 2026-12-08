"""Pruebas de seguridad básicas de la API."""
import json
from pathlib import Path

import pytest

from backend import create_app
from tests.conftest import login

pytestmark = pytest.mark.security

PROTECTED = [
    ("get", "/api/me"),
    ("post", "/api/logout"),
    ("get", "/api/products"),
    ("post", "/api/products"),
    ("post", "/api/products/reset"),
    ("get", "/api/products/1"),
    ("put", "/api/products/1"),
    ("delete", "/api/products/1"),
]


@pytest.mark.parametrize("method, path", PROTECTED)
def test_endpoints_protegidos_sin_token(client, method, path):
    r = getattr(client, method)(path, json={})
    assert r.status_code == 401
    assert r.get_json() == {"error": "Sesión inválida o expirada"}


@pytest.mark.parametrize("header", [
    "Bearer ", "Bearer token-falso", "token-sin-bearer", "Basic YWRtaW46YWRtaW4xMjM=",
])
def test_cabeceras_authorization_invalidas(client, header):
    assert client.get("/api/products", headers={"Authorization": header}).status_code == 401


def test_password_nunca_aparece_en_respuestas(client):
    r = login(client)
    h = {"Authorization": f"Bearer {r.get_json()['token']}"}
    bodies = [r.get_data(as_text=True), client.get("/api/me", headers=h).get_data(as_text=True)]
    assert all("admin123" not in b and "password" not in b for b in bodies)


def test_tokens_unicos_y_largos(client):
    tokens = {login(client).get_json()["token"] for _ in range(100)}
    assert len(tokens) == 100
    assert all(len(t) >= 40 for t in tokens)


def test_un_token_no_accede_a_datos_de_otra_sesion(client):
    h1 = {"Authorization": f"Bearer {login(client).get_json()['token']}"}
    h2 = {"Authorization": f"Bearer {login(client).get_json()['token']}"}
    client.put("/api/products/1", json={"name": "Solo sesión 1"}, headers=h1)
    assert client.get("/api/products/1", headers=h2).get_json()["name"] != "Solo sesión 1"


def test_html_malicioso_se_guarda_como_texto(client, auth_headers, valid_payload):
    """El backend no ejecuta ni interpreta HTML; el escape se verifica en la prueba E2E."""
    payload = dict(valid_payload, name="<script>alert(1)</script>")
    r = client.post("/api/products", json=payload, headers=auth_headers)
    assert r.status_code == 201
    assert json.loads(r.get_data())["name"] == "<script>alert(1)</script>"


def test_frontend_escapa_contenido_de_usuario():
    """Inspección estática: todos los campos de texto del producto pasan por escapeHtml."""
    js = (Path(__file__).resolve().parents[2] / "static/js/app.js").read_text(encoding="utf-8")
    for field in ("p.name", "p.description", "p.category", "p.emoji"):
        assert f"escapeHtml({field})" in js


def test_modo_debug_desactivado_por_defecto(monkeypatch):
    monkeypatch.delenv("FLASK_DEBUG", raising=False)
    assert create_app().debug is False


def test_app_py_no_fuerza_modo_debug():
    """Con debug=True fijo, el depurador de Werkzeug permite ejecutar código remoto."""
    src = (Path(__file__).resolve().parents[2] / "app.py").read_text(encoding="utf-8")
    assert "debug=True" not in src
