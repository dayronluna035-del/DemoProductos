"""Pruebas unitarias de las entidades User y Product."""
import pytest

from backend.models import Product, User

pytestmark = pytest.mark.unit


def make_product(**overrides):
    data = {"name": "Teclado", "category": "Gaming", "price": 10.0, "stock": 10}
    data.update(overrides)
    return Product(**data)


class TestProduct:
    @pytest.mark.parametrize(
        "stock, expected",
        [(0, "out"), (1, "low"), (5, "low"), (6, "ok"), (100, "ok")],
    )
    def test_stock_status_segun_umbral(self, stock, expected):
        assert make_product(stock=stock).stock_status == expected

    def test_valor_de_inventario_redondeado(self):
        assert make_product(price=19.99, stock=3).inventory_value == 59.97

    def test_valores_por_defecto(self):
        p = make_product()
        assert p.id is None
        assert p.emoji == "📦"
        assert p.description == ""
        assert p.created_at
        assert p.updated_at is None

    def test_update_modifica_campos_y_marca_fecha(self):
        p = make_product()
        p.update(name="Nuevo", price=20.0)
        assert (p.name, p.price) == ("Nuevo", 20.0)
        assert p.updated_at is not None

    def test_update_no_modifica_id_ni_fecha_de_creacion(self):
        p = make_product(id=7)
        created = p.created_at
        p.update(id=99, created_at="2000-01-01")
        assert p.id == 7
        assert p.created_at == created

    def test_update_ignora_atributos_desconocidos(self):
        p = make_product()
        p.update(color="rojo")
        assert not hasattr(p, "color")

    def test_to_dict_incluye_estado_y_excluye_constantes(self):
        data = make_product(stock=0, id=1).to_dict()
        assert data["stock_status"] == "out"
        assert data["id"] == 1
        assert "LOW_STOCK_THRESHOLD" not in data
        assert set(data) == {
            "id", "name", "category", "price", "stock", "description",
            "emoji", "created_at", "updated_at", "stock_status",
        }


class TestUser:
    def test_check_password(self):
        u = User("admin", "secreta", "Admin")
        assert u.check_password("secreta")
        assert not u.check_password("SECRETA")
        assert not u.check_password("")

    def test_datos_publicos_no_exponen_password(self):
        data = User("admin", "secreta", "Admin").to_public_dict()
        assert data == {"username": "admin", "name": "Admin"}
