"""Pruebas unitarias de los repositorios en memoria."""
import pytest

from backend.exceptions import NotFoundError
from backend.models import Product
from backend.repositories import InMemoryProductRepository, InMemoryUserRepository, ProductRepository
from backend.seed import DEMO_USERS, SEED_PRODUCTS

pytestmark = pytest.mark.unit


class TestInMemoryProductRepository:
    def test_carga_inicial_con_ids_consecutivos(self, repo):
        items = repo.all()
        assert len(items) == len(SEED_PRODUCTS) == 8
        assert [p.id for p in items] == list(range(1, 9))

    def test_add_asigna_id_incremental(self, repo):
        p = repo.add(Product(name="X1", category="Audio", price=1, stock=1))
        q = repo.add(Product(name="X2", category="Audio", price=1, stock=1))
        assert (p.id, q.id) == (9, 10)
        assert repo.get(10) is q

    def test_get_inexistente_lanza_not_found(self, repo):
        with pytest.raises(NotFoundError):
            repo.get(999)

    def test_remove_elimina_y_devuelve(self, repo):
        removed = repo.remove(1)
        assert removed.id == 1
        assert len(repo.all()) == 7
        with pytest.raises(NotFoundError):
            repo.get(1)

    def test_remove_inexistente_lanza_not_found(self, repo):
        with pytest.raises(NotFoundError):
            repo.remove(999)

    def test_ids_no_se_reutilizan_tras_borrar(self, repo):
        repo.remove(8)
        p = repo.add(Product(name="Nuevo", category="Audio", price=1, stock=1))
        assert p.id == 9

    def test_reset_restaura_semilla_e_ids(self, repo):
        repo.remove(1)
        repo.get(2).update(name="Cambiado")
        repo.add(Product(name="Extra", category="Audio", price=1, stock=1))
        items = repo.reset()
        assert len(items) == 8
        assert repo.get(1).name == SEED_PRODUCTS[0]["name"]
        assert repo.get(2).name == SEED_PRODUCTS[1]["name"]
        assert max(p.id for p in items) == 8

    def test_modificar_no_altera_los_datos_semilla(self, repo):
        original = SEED_PRODUCTS[0]["name"]
        repo.get(1).update(name="Mutado")
        assert SEED_PRODUCTS[0]["name"] == original

    def test_repositorios_independientes(self):
        a = InMemoryProductRepository(SEED_PRODUCTS)
        b = InMemoryProductRepository(SEED_PRODUCTS)
        a.remove(1)
        assert len(a.all()) == 7
        assert len(b.all()) == 8

    def test_repositorio_abstracto_no_instanciable(self):
        with pytest.raises(TypeError):
            ProductRepository()


class TestInMemoryUserRepository:
    def test_find_existente(self):
        users = InMemoryUserRepository(DEMO_USERS)
        assert users.find("admin").name == "Administrador"

    def test_find_inexistente(self):
        assert InMemoryUserRepository(DEMO_USERS).find("nadie") is None
