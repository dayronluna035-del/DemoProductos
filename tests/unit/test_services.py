"""Pruebas unitarias de los servicios (lógica de negocio) y excepciones."""
import pytest

from backend.exceptions import AppError, AuthenticationError, NotFoundError, ValidationError
from backend.repositories import InMemoryUserRepository
from backend.seed import DEMO_USERS, SEED_PRODUCTS
from backend.services import AuthService, ProductService, build_session_manager

pytestmark = pytest.mark.unit


@pytest.fixture
def sessions():
    return build_session_manager(SEED_PRODUCTS)


@pytest.fixture
def auth(sessions):
    return AuthService(InMemoryUserRepository(DEMO_USERS), sessions)


@pytest.fixture
def service(repo, validator):
    return ProductService(repo, validator)


class TestAuthService:
    def test_login_correcto_crea_sesion(self, auth, sessions):
        s = auth.login("admin", "admin123")
        assert s.user.username == "admin"
        assert sessions.get(s.token) is s

    @pytest.mark.parametrize("username", ["ADMIN", "  admin  ", "Admin"])
    def test_usuario_insensible_a_mayusculas_y_espacios(self, auth, username):
        assert auth.login(username, "admin123").user.username == "admin"

    @pytest.mark.parametrize("username, password", [
        ("admin", "mala"), ("admin", ""), ("admin", "ADMIN123"), ("otro", "admin123"), ("", ""),
    ])
    def test_login_incorrecto(self, auth, username, password):
        with pytest.raises(AuthenticationError, match="Usuario o contraseña incorrectos"):
            auth.login(username, password)

    def test_logout_invalida_token(self, auth, sessions):
        s = auth.login("admin", "admin123")
        auth.logout(s.token)
        with pytest.raises(AuthenticationError):
            sessions.get(s.token)

    def test_logout_de_token_desconocido_no_falla(self, auth):
        auth.logout("no-existe")


class TestSessionManager:
    @pytest.mark.parametrize("token", ["", None, "inventado"])
    def test_token_invalido(self, sessions, token):
        with pytest.raises(AuthenticationError):
            sessions.get(token)

    def test_cada_sesion_tiene_inventario_propio(self, auth):
        s1 = auth.login("admin", "admin123")
        s2 = auth.login("admin", "admin123")
        assert s1.token != s2.token
        assert s1.products is not s2.products
        s1.products.remove(1)
        assert len(s2.products.all()) == 8


class TestProductService:
    def test_list(self, service):
        assert len(service.list()) == 8

    def test_create_valida_y_persiste(self, service, valid_payload):
        p = service.create(valid_payload)
        assert p.id == 9
        assert service.get(9).name == "Micrófono Stellar"

    def test_create_invalido_no_persiste(self, service):
        with pytest.raises(ValidationError):
            service.create({"name": "x"})
        assert len(service.list()) == 8

    def test_update_parcial(self, service):
        p = service.update(1, {"stock": 0})
        assert p.stock == 0
        assert p.stock_status == "out"
        assert p.name == SEED_PRODUCTS[0]["name"]

    def test_update_invalido_no_modifica_producto(self, service):
        before = service.get(1).to_dict()
        with pytest.raises(ValidationError):
            service.update(1, {"name": "Válido", "price": -1})
        assert service.get(1).to_dict() == before

    def test_update_inexistente(self, service):
        with pytest.raises(NotFoundError):
            service.update(999, {"stock": 1})

    def test_delete(self, service):
        service.delete(1)
        assert len(service.list()) == 7

    def test_reset(self, service, valid_payload):
        service.create(valid_payload)
        service.delete(1)
        assert len(service.reset()) == 8


class TestExcepciones:
    @pytest.mark.parametrize("cls, status", [
        (AppError, 400), (ValidationError, 422), (NotFoundError, 404), (AuthenticationError, 401),
    ])
    def test_codigos_http(self, cls, status):
        assert cls("x").status_code == status

    def test_to_dict_sin_y_con_campos(self):
        assert AppError("Error").to_dict() == {"error": "Error"}
        assert ValidationError("E", {"name": "m"}).to_dict() == {"error": "E", "fields": {"name": "m"}}
