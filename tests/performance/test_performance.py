"""Pruebas de rendimiento ligeras (umbrales generosos para cualquier equipo).

Los tiempos medidos se guardan en reports/performance.json para el informe.
"""
import json
import time
from pathlib import Path

import pytest

from backend.services import ProductService

pytestmark = pytest.mark.performance

RESULTS_FILE = Path(__file__).resolve().parents[2] / "reports" / "performance.json"
_results = {}


def _record(name, seconds, threshold, detail):
    _results[name] = {"seconds": round(seconds, 4), "threshold": threshold, "detail": detail}
    RESULTS_FILE.parent.mkdir(exist_ok=True)
    RESULTS_FILE.write_text(json.dumps(_results, indent=2, ensure_ascii=False), encoding="utf-8")


def test_crear_1000_productos_en_servicio(repo, validator, valid_payload):
    service = ProductService(repo, validator)
    start = time.perf_counter()
    for i in range(1000):
        service.create(dict(valid_payload, name=f"Producto {i}"))
    elapsed = time.perf_counter() - start
    _record("servicio_crear_1000", elapsed, 1.0, "1000 altas con validación (capa de servicio)")
    assert len(service.list()) == 1008
    assert elapsed < 1.0


def test_api_200_altas_y_listado(client, auth_headers, valid_payload):
    start = time.perf_counter()
    for i in range(200):
        assert client.post("/api/products", json=dict(valid_payload, name=f"P{i}"), headers=auth_headers).status_code == 201
    create_elapsed = time.perf_counter() - start
    _record("api_crear_200", create_elapsed, 2.0, "200 peticiones POST /api/products")

    start = time.perf_counter()
    r = client.get("/api/products", headers=auth_headers)
    list_elapsed = time.perf_counter() - start
    _record("api_listar_208", list_elapsed, 0.2, "GET /api/products con 208 productos")

    assert len(r.get_json()) == 208
    assert create_elapsed < 2.0
    assert list_elapsed < 0.2


def test_100_logins_consecutivos(client):
    start = time.perf_counter()
    for _ in range(100):
        assert client.post("/api/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    elapsed = time.perf_counter() - start
    _record("api_login_100", elapsed, 2.0, "100 inicios de sesión consecutivos")
    assert elapsed < 2.0
