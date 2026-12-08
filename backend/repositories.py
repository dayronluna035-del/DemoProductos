"""Repositorios: abstraen dónde viven los datos.

Hoy todo vive en memoria; mañana bastaría con crear, por ejemplo,
`SQLProductRepository(ProductRepository)` sin tocar servicios ni rutas.
"""
from __future__ import annotations

import copy
from abc import ABC, abstractmethod
from typing import Dict, Iterable, List, Optional

from .exceptions import NotFoundError
from .models import Product, User


class ProductRepository(ABC):
    @abstractmethod
    def all(self) -> List[Product]: ...

    @abstractmethod
    def get(self, product_id: int) -> Product: ...

    @abstractmethod
    def add(self, product: Product) -> Product: ...

    @abstractmethod
    def remove(self, product_id: int) -> Product: ...

    @abstractmethod
    def reset(self) -> List[Product]: ...


class InMemoryProductRepository(ProductRepository):
    """Lista de productos en memoria, recargable desde datos semilla."""

    def __init__(self, seed: Iterable[dict]):
        self._seed = list(seed)
        self._items: Dict[int, Product] = {}
        self._next_id = 1
        self.reset()

    def all(self) -> List[Product]:
        return list(self._items.values())

    def get(self, product_id: int) -> Product:
        product = self._items.get(product_id)
        if product is None:
            raise NotFoundError("Producto no encontrado")
        return product

    def add(self, product: Product) -> Product:
        product.id = self._next_id
        self._items[product.id] = product
        self._next_id += 1
        return product

    def remove(self, product_id: int) -> Product:
        product = self.get(product_id)
        del self._items[product_id]
        return product

    def reset(self) -> List[Product]:
        self._items.clear()
        self._next_id = 1
        for raw in copy.deepcopy(self._seed):
            self.add(Product(**raw))
        return self.all()


class InMemoryUserRepository:
    def __init__(self, users: Iterable[dict]):
        self._users: Dict[str, User] = {u["username"]: User(**u) for u in users}

    def find(self, username: str) -> Optional[User]:
        return self._users.get(username)
