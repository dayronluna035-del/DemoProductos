"""Pruebas de aceptación: cada clase es una historia de usuario (HU) y cada
prueba un criterio de aceptación escrito en formato Dado / Cuando / Entonces.

Se ejecutan contra la API completa, como lo haría el frontend.
"""
import pytest

from tests.conftest import login

pytestmark = pytest.mark.acceptance


def token_headers(client):
    return {"Authorization": f"Bearer {login(client).get_json()['token']}"}


class TestHU01IniciarSesion:
    """Como administrador quiero iniciar sesión para acceder al panel de productos."""

    def test_credenciales_validas_dan_acceso(self, client):
        # Dado un usuario registrado / Cuando ingresa usuario y contraseña correctos
        r = login(client)
        # Entonces obtiene un token y su nombre para mostrar en el panel
        assert r.status_code == 200
        assert r.get_json()["user"]["name"] == "Administrador"

    def test_credenciales_invalidas_muestran_mensaje(self, client):
        # Cuando ingresa una contraseña incorrecta / Entonces ve un mensaje claro y no obtiene token
        r = login(client, password="incorrecta")
        assert r.status_code == 401
        assert "token" not in r.get_json()
        assert r.get_json()["error"] == "Usuario o contraseña incorrectos"

    def test_sin_sesion_no_se_ve_el_catalogo(self, client):
        assert client.get("/api/products").status_code == 401


class TestHU02ConsultarCatalogo:
    """Como administrador quiero ver el catálogo con su información y estado de stock."""

    def test_catalogo_inicial_con_datos_para_la_interfaz(self, client):
        h = token_headers(client)
        products = client.get("/api/products", headers=h).get_json()
        assert len(products) == 8
        required = {"id", "name", "category", "price", "stock", "description", "emoji", "stock_status"}
        assert all(required <= set(p) for p in products)

    def test_metricas_del_panel(self, client):
        # Las métricas que calcula el frontend coinciden con las esperadas para la semilla
        h = token_headers(client)
        products = client.get("/api/products", headers=h).get_json()
        assert sum(p["stock"] for p in products) == 149
        assert round(sum(p["price"] * p["stock"] for p in products), 2) == 39187.37
        assert sum(p["stock_status"] != "ok" for p in products) == 3


class TestHU03CrearProducto:
    """Como administrador quiero registrar un producto nuevo."""

    def test_producto_creado_aparece_en_el_catalogo(self, client, valid_payload):
        h = token_headers(client)
        client.post("/api/products", json=valid_payload, headers=h)
        names = [p["name"] for p in client.get("/api/products", headers=h).get_json()]
        assert valid_payload["name"] in names
        assert len(names) == 9

    def test_datos_incompletos_indican_que_corregir(self, client):
        h = token_headers(client)
        r = client.post("/api/products", json={"name": "Solo nombre"}, headers=h)
        assert r.status_code == 422
        assert {"category", "price", "stock"} <= set(r.get_json()["fields"])


class TestHU04EditarProducto:
    """Como administrador quiero editar un producto existente."""

    def test_cambios_se_reflejan_en_el_catalogo(self, client):
        h = token_headers(client)
        client.put("/api/products/3", json={"price": 99.0, "stock": 0}, headers=h)
        p = client.get("/api/products/3", headers=h).get_json()
        assert (p["price"], p["stock"], p["stock_status"]) == (99.0, 0, "out")


class TestHU05EliminarProducto:
    """Como administrador quiero eliminar un producto que ya no vendo."""

    def test_producto_eliminado_desaparece(self, client):
        h = token_headers(client)
        client.delete("/api/products/5", headers=h)
        ids = [p["id"] for p in client.get("/api/products", headers=h).get_json()]
        assert 5 not in ids and len(ids) == 7


class TestHU06DatosSoloEnTiempoReal:
    """Como usuario quiero que los cambios se descarten al refrescar la página."""

    def test_al_refrescar_se_restaura_el_catalogo(self, client, valid_payload):
        h = token_headers(client)
        client.post("/api/products", json=valid_payload, headers=h)
        client.delete("/api/products/1", headers=h)
        # El frontend llama a /reset en cada carga de página
        restored = client.post("/api/products/reset", headers=h).get_json()
        assert len(restored) == 8
        assert valid_payload["name"] not in [p["name"] for p in restored]


class TestHU07CerrarSesion:
    """Como administrador quiero cerrar sesión para proteger el panel."""

    def test_tras_cerrar_sesion_el_token_deja_de_servir(self, client):
        h = token_headers(client)
        client.post("/api/logout", headers=h)
        assert client.get("/api/products", headers=h).status_code == 401


class TestHU08SesionesIndependientes:
    """Como usuario quiero que mis cambios no afecten a otras sesiones abiertas."""

    def test_cambios_aislados_por_sesion(self, client):
        h1, h2 = token_headers(client), token_headers(client)
        client.delete("/api/products/1", headers=h1)
        assert len(client.get("/api/products", headers=h1).get_json()) == 7
        assert len(client.get("/api/products", headers=h2).get_json()) == 8
