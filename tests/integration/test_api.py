"""Pruebas de integración: Flask + controladores + servicios + repositorios vía HTTP."""
import pytest

from tests.conftest import login

pytestmark = pytest.mark.integration


class TestPaginaYEstaticos:
    def test_pagina_principal(self, client):
        r = client.get("/")
        assert r.status_code == 200
        assert r.mimetype == "text/html"
        assert "Nova Store" in r.get_data(as_text=True)

    @pytest.mark.parametrize("path, mimetype", [
        ("/static/css/styles.css", "text/css"),
        ("/static/js/app.js", "text/javascript"),
    ])
    def test_archivos_estaticos(self, client, path, mimetype):
        r = client.get(path)
        assert r.status_code == 200
        assert r.mimetype == mimetype
        r.close()


class TestAuthApi:
    def test_login_correcto(self, client):
        r = login(client)
        body = r.get_json()
        assert r.status_code == 200
        assert len(body["token"]) >= 40
        assert body["user"] == {"username": "admin", "name": "Administrador"}

    def test_login_incorrecto(self, client):
        r = login(client, password="mala")
        assert r.status_code == 401
        assert r.get_json() == {"error": "Usuario o contraseña incorrectos"}

    @pytest.mark.parametrize("kwargs", [{}, {"data": "no-json"}, {"json": {}}])
    def test_login_sin_cuerpo_valido(self, client, kwargs):
        assert client.post("/api/login", **kwargs).status_code == 401

    def test_me_con_token(self, client, auth_headers):
        assert client.get("/api/me", headers=auth_headers).get_json()["username"] == "admin"

    def test_logout_invalida_el_token(self, client, auth_headers):
        assert client.post("/api/logout", headers=auth_headers).get_json() == {"ok": True}
        assert client.get("/api/me", headers=auth_headers).status_code == 401

    def test_categorias_publicas(self, client):
        r = client.get("/api/categories")
        assert r.status_code == 200
        assert "Audio" in r.get_json()


class TestProductsApi:
    def test_listar(self, client, auth_headers):
        r = client.get("/api/products", headers=auth_headers)
        assert r.status_code == 200
        assert len(r.get_json()) == 8

    def test_ciclo_crud_completo(self, client, auth_headers, valid_payload):
        h = auth_headers
        created = client.post("/api/products", json=valid_payload, headers=h)
        assert created.status_code == 201
        pid = created.get_json()["id"]
        assert pid == 9

        got = client.get(f"/api/products/{pid}", headers=h).get_json()
        assert got["name"] == valid_payload["name"]
        assert got["stock_status"] == "ok"

        updated = client.put(f"/api/products/{pid}", json={"stock": 2}, headers=h)
        assert updated.status_code == 200
        assert updated.get_json()["stock_status"] == "low"
        assert updated.get_json()["updated_at"]

        assert client.delete(f"/api/products/{pid}", headers=h).status_code == 200
        assert client.get(f"/api/products/{pid}", headers=h).status_code == 404

    def test_crear_invalido_devuelve_422_con_campos(self, client, auth_headers):
        r = client.post("/api/products", json={"name": "x", "price": -1}, headers=auth_headers)
        body = r.get_json()
        assert r.status_code == 422
        assert body["error"] == "Revisa los campos del formulario"
        assert set(body["fields"]) == {"name", "category", "price", "stock"}

    @pytest.mark.parametrize("method", ["get", "put", "delete"])
    def test_producto_inexistente_404(self, client, auth_headers, method):
        r = getattr(client, method)("/api/products/999", json={}, headers=auth_headers)
        assert r.status_code == 404
        assert r.get_json() == {"error": "Producto no encontrado"}

    def test_id_no_numerico_404(self, client, auth_headers):
        assert client.get("/api/products/abc", headers=auth_headers).status_code == 404

    def test_metodo_no_permitido_405(self, client, auth_headers):
        assert client.patch("/api/products/1", json={}, headers=auth_headers).status_code == 405

    def test_reset_restaura_catalogo(self, client, auth_headers):
        client.delete("/api/products/1", headers=auth_headers)
        client.delete("/api/products/2", headers=auth_headers)
        r = client.post("/api/products/reset", headers=auth_headers)
        assert r.status_code == 200
        assert [p["id"] for p in r.get_json()] == list(range(1, 9))

    def test_respuesta_utf8_con_emojis(self, client, auth_headers):
        raw = client.get("/api/products", headers=auth_headers).get_data()
        assert "💻".encode() in raw
        assert "Tecnología".encode() in raw

    @pytest.mark.parametrize("body", [[1, 2], "texto", 123])
    def test_cuerpo_json_que_no_es_objeto(self, client, auth_headers, body):
        r = client.post("/api/products", json=body, headers=auth_headers)
        assert r.status_code == 422

    @pytest.mark.parametrize("body", [[1, 2], "texto"])
    def test_login_con_json_que_no_es_objeto(self, client, body):
        assert client.post("/api/login", json=body).status_code in (401, 422)
