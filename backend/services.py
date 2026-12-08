"""Lógica de negocio: autenticación, sesiones y productos."""
from __future__ import annotations

import secrets
from typing import Any, Callable, Dict, List, Optional

from .exceptions import AuthenticationError
from .models import Product, User
from .repositories import InMemoryProductRepository, InMemoryUserRepository, ProductRepository
from .validators import ProductValidator


class UserSession:
    """Sesión de un usuario logueado con su propio inventario en memoria."""

    def __init__(self, token: str, user: User, products: ProductRepository):
        self.token = token
        self.user = user
        self.products = products


class SessionManager:
    """Crea, busca y destruye sesiones (token -> UserSession)."""

    def __init__(self, repository_factory: Callable[[], ProductRepository]):
        self._sessions: Dict[str, UserSession] = {}
        self._repository_factory = repository_factory

    def create(self, user: User) -> UserSession:
        token = secrets.token_urlsafe(32)
        session = UserSession(token, user, self._repository_factory())
        self._sessions[token] = session
        return session

    def get(self, token: str) -> UserSession:
        session = self._sessions.get(token) if token else None
        if session is None:
            raise AuthenticationError("Sesión inválida o expirada")
        return session

    def destroy(self, token: str) -> None:
        self._sessions.pop(token, None)


class AuthService:
    def __init__(self, users: InMemoryUserRepository, sessions: SessionManager):
        self._users = users
        self._sessions = sessions

    def login(self, username: str, password: str) -> UserSession:
        user: Optional[User] = self._users.find(username.strip().lower())
        if user is None or not user.check_password(password):
            raise AuthenticationError("Usuario o contraseña incorrectos")
        return self._sessions.create(user)

    def logout(self, token: str) -> None:
        self._sessions.destroy(token)


class ProductService:
    """Casos de uso del CRUD sobre el repositorio de una sesión."""

    def __init__(self, repository: ProductRepository, validator: ProductValidator):
        self._repo = repository
        self._validator = validator

    def list(self) -> List[Product]:
        return self._repo.all()

    def get(self, product_id: int) -> Product:
        return self._repo.get(product_id)

    def create(self, data: Dict[str, Any]) -> Product:
        clean = self._validator.validate(data)
        return self._repo.add(Product(**clean))

    def update(self, product_id: int, data: Dict[str, Any]) -> Product:
        product = self._repo.get(product_id)
        clean = self._validator.validate(data, partial=True)
        product.update(**clean)
        return product

    def delete(self, product_id: int) -> Product:
        return self._repo.remove(product_id)

    def reset(self) -> List[Product]:
        return self._repo.reset()


def build_session_manager(seed: List[dict]) -> SessionManager:
    return SessionManager(lambda: InMemoryProductRepository(seed))
