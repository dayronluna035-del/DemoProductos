"""Capa HTTP: controladores que traducen peticiones a llamadas de servicio."""
from __future__ import annotations

from functools import wraps
from typing import Callable, List

from flask import Blueprint, g, jsonify, request

from .exceptions import AppError, ValidationError
from .services import AuthService, ProductService, SessionManager
from .validators import ProductValidator


class BaseController:
    """Comportamiento común: blueprint, autenticación y manejo de errores."""

    def __init__(self, name: str, sessions: SessionManager, url_prefix: str = "/api"):
        self.sessions = sessions
        self.blueprint = Blueprint(name, __name__, url_prefix=url_prefix)
        self.blueprint.register_error_handler(AppError, self._handle_app_error)
        self.register_routes()

    def register_routes(self) -> None:  # pragma: no cover - lo implementan las subclases
        raise NotImplementedError

    @staticmethod
    def _handle_app_error(error: AppError):
        return jsonify(error.to_dict()), error.status_code

    @staticmethod
    def _json() -> dict:
        data = request.get_json(silent=True)
        if data is None:
            return {}
        if not isinstance(data, dict):
            raise ValidationError("El cuerpo de la petición debe ser un objeto JSON")
        return data

    def authenticated(self, fn: Callable) -> Callable:
        """Decorador: carga la sesión del token Bearer en `g.session`."""

        @wraps(fn)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            token = header[7:] if header.startswith("Bearer ") else ""
            g.session = self.sessions.get(token)
            return fn(*args, **kwargs)

        return wrapper


class AuthController(BaseController):
    def __init__(self, auth: AuthService, sessions: SessionManager):
        self.auth = auth
        super().__init__("auth", sessions)

    def register_routes(self) -> None:
        bp = self.blueprint
        bp.add_url_rule("/login", view_func=self.login, methods=["POST"])
        bp.add_url_rule("/logout", view_func=self.authenticated(self.logout), methods=["POST"])
        bp.add_url_rule("/me", view_func=self.authenticated(self.me), methods=["GET"])

    def login(self):
        data = self._json()
        session = self.auth.login(str(data.get("username", "")), str(data.get("password", "")))
        return jsonify({"token": session.token, "user": session.user.to_public_dict()})

    def logout(self):
        self.auth.logout(g.session.token)
        return jsonify({"ok": True})

    def me(self):
        return jsonify(g.session.user.to_public_dict())


class ProductController(BaseController):
    def __init__(self, sessions: SessionManager, validator: ProductValidator, categories: List[str]):
        self.validator = validator
        self.categories = categories
        super().__init__("products", sessions)

    def register_routes(self) -> None:
        bp, auth = self.blueprint, self.authenticated
        bp.add_url_rule("/categories", view_func=self.list_categories, methods=["GET"])
        bp.add_url_rule("/products", view_func=auth(self.list), methods=["GET"])
        bp.add_url_rule("/products", view_func=auth(self.create), methods=["POST"], endpoint="create")
        bp.add_url_rule("/products/reset", view_func=auth(self.reset), methods=["POST"])
        bp.add_url_rule("/products/<int:pid>", view_func=auth(self.get), methods=["GET"])
        bp.add_url_rule("/products/<int:pid>", view_func=auth(self.update), methods=["PUT"], endpoint="update")
        bp.add_url_rule("/products/<int:pid>", view_func=auth(self.delete), methods=["DELETE"], endpoint="delete")

    @property
    def service(self) -> ProductService:
        """Servicio ligado al inventario de la sesión actual."""
        return ProductService(g.session.products, self.validator)

    def list_categories(self):
        return jsonify(self.categories)

    def list(self):
        return jsonify([p.to_dict() for p in self.service.list()])

    def get(self, pid: int):
        return jsonify(self.service.get(pid).to_dict())

    def create(self):
        return jsonify(self.service.create(self._json()).to_dict()), 201

    def update(self, pid: int):
        return jsonify(self.service.update(pid, self._json()).to_dict())

    def delete(self, pid: int):
        return jsonify(self.service.delete(pid).to_dict())

    def reset(self):
        return jsonify([p.to_dict() for p in self.service.reset()])
