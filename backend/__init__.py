"""Paquete backend de DemoProductos.

Arquitectura en capas (POO):
    models        -> entidades (User, Product)
    repositories  -> acceso a datos en memoria (abstracto + implementación)
    validators    -> validación de entrada
    services      -> lógica de negocio (Auth, Sesiones, Productos)
    api           -> controladores HTTP (Flask blueprints)
"""
from __future__ import annotations

from pathlib import Path

from flask import Flask, render_template

from .api import AuthController, ProductController
from .repositories import InMemoryUserRepository
from .seed import CATEGORIES, DEMO_USERS, SEED_PRODUCTS
from .services import AuthService, build_session_manager
from .validators import ProductValidator

ROOT = Path(__file__).resolve().parent.parent


class DemoProductosApp:
    """Ensambla dependencias y construye la aplicación Flask."""

    def __init__(self):
        self.sessions = build_session_manager(SEED_PRODUCTS)
        self.users = InMemoryUserRepository(DEMO_USERS)
        self.auth = AuthService(self.users, self.sessions)
        self.validator = ProductValidator(CATEGORIES)
        self.flask = self._build_flask()

    def _build_flask(self) -> Flask:
        app = Flask(
            __name__,
            template_folder=str(ROOT / "templates"),
            static_folder=str(ROOT / "static"),
        )
        app.json.ensure_ascii = False  # emojis y tildes tal cual en el JSON
        app.add_url_rule("/", view_func=lambda: render_template("index.html"), endpoint="index")
        app.register_blueprint(AuthController(self.auth, self.sessions).blueprint)
        app.register_blueprint(ProductController(self.sessions, self.validator, CATEGORIES).blueprint)
        return app


def create_app() -> Flask:
    return DemoProductosApp().flask
