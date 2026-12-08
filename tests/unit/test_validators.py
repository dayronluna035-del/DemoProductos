"""Pruebas unitarias de ProductValidator (particiones de equivalencia y valores límite)."""
import pytest

from backend.exceptions import ValidationError

pytestmark = pytest.mark.unit


def errors_of(validator, payload, partial=False):
    with pytest.raises(ValidationError) as exc:
        validator.validate(payload, partial=partial)
    return exc.value.fields


class TestPayloadValido:
    def test_normaliza_tipos_y_espacios(self, validator):
        clean = validator.validate({
            "name": "  Lámpara  ", "category": "Hogar", "price": "19.999",
            "stock": "4", "description": "  Luz  ",
        })
        assert clean == {
            "name": "Lámpara", "category": "Hogar", "price": 20.0,
            "stock": 4, "description": "Luz", "emoji": "📦",
        }

    def test_descripcion_se_trunca_a_200(self, validator, valid_payload):
        valid_payload["description"] = "x" * 250
        assert len(validator.validate(valid_payload)["description"]) == 200

    def test_acumula_todos_los_errores(self, validator):
        fields = errors_of(validator, {})
        assert set(fields) == {"name", "category", "price", "stock"}


class TestNombre:
    @pytest.mark.parametrize("name", ["ab", "x" * 60])
    def test_limites_validos(self, validator, valid_payload, name):
        valid_payload["name"] = name
        assert validator.validate(valid_payload)["name"] == name

    @pytest.mark.parametrize("name", ["", "a", "   ", "x" * 61, None])
    def test_limites_invalidos(self, validator, valid_payload, name):
        valid_payload["name"] = name
        assert "name" in errors_of(validator, valid_payload)


class TestCategoria:
    @pytest.mark.parametrize("category", ["", "Comida", "audio", None])
    def test_categoria_fuera_de_catalogo(self, validator, valid_payload, category):
        valid_payload["category"] = category
        assert "category" in errors_of(validator, valid_payload)


class TestPrecio:
    @pytest.mark.parametrize("price, expected", [(0, 0.0), ("0", 0.0), (1299.99, 1299.99), ("5", 5.0)])
    def test_precios_validos(self, validator, valid_payload, price, expected):
        valid_payload["price"] = price
        assert validator.validate(valid_payload)["price"] == expected

    @pytest.mark.parametrize("price", [-0.01, -1, "abc", "", None, [], "nan", "inf", float("inf"), True])
    def test_precios_invalidos(self, validator, valid_payload, price):
        valid_payload["price"] = price
        assert "price" in errors_of(validator, valid_payload)


class TestStock:
    @pytest.mark.parametrize("stock, expected", [(0, 0), ("12", 12), (500, 500)])
    def test_stock_valido(self, validator, valid_payload, stock, expected):
        valid_payload["stock"] = stock
        assert validator.validate(valid_payload)["stock"] == expected

    @pytest.mark.parametrize("stock", [-1, "abc", "2.5", 2.5, None, "", True])
    def test_stock_invalido(self, validator, valid_payload, stock):
        valid_payload["stock"] = stock
        assert "stock" in errors_of(validator, valid_payload)


class TestEmoji:
    def test_emoji_por_defecto(self, validator, valid_payload):
        valid_payload["emoji"] = "   "
        assert validator.validate(valid_payload)["emoji"] == "📦"


class TestValidacionParcial:
    def test_solo_valida_campos_enviados(self, validator):
        assert validator.validate({"stock": 3}, partial=True) == {"stock": 3}

    def test_parcial_tambien_rechaza_valores_invalidos(self, validator):
        assert errors_of(validator, {"price": -5}, partial=True) == {
            "price": "El precio debe ser un número mayor o igual a 0"
        }

    def test_parcial_vacio_no_cambia_nada(self, validator):
        assert validator.validate({}, partial=True) == {}
