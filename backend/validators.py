"""Validación de datos de entrada."""
from __future__ import annotations

import math
from numbers import Number
from typing import Any, Callable, Dict, List

from .exceptions import ValidationError


class ProductValidator:
    """Valida y normaliza el payload de un producto.

    Cada campo tiene su propio método `_clean_<campo>`; añadir un campo
    nuevo es tan simple como añadir un método y registrarlo en FIELDS.
    """

    FIELDS = ("name", "category", "price", "stock", "description", "emoji")

    def __init__(self, categories: List[str]):
        self.categories = categories

    def validate(self, data: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
        clean: Dict[str, Any] = {}
        errors: Dict[str, str] = {}

        for name in self.FIELDS:
            if partial and name not in data:
                continue
            cleaner: Callable[[Any], Any] = getattr(self, f"_clean_{name}")
            try:
                clean[name] = cleaner(data.get(name))
            except ValueError as exc:
                errors[name] = str(exc)

        if errors:
            raise ValidationError("Revisa los campos del formulario", errors)
        return clean

    # ---- Limpiadores por campo ----
    @staticmethod
    def _clean_name(value: Any) -> str:
        name = str(value or "").strip()
        if len(name) < 2:
            raise ValueError("El nombre debe tener al menos 2 caracteres")
        if len(name) > 60:
            raise ValueError("El nombre no puede superar 60 caracteres")
        return name

    def _clean_category(self, value: Any) -> str:
        category = str(value or "").strip()
        if category not in self.categories:
            raise ValueError("Selecciona una categoría válida")
        return category

    @staticmethod
    def _clean_price(value: Any) -> float:
        message = "El precio debe ser un número mayor o igual a 0"
        if isinstance(value, bool):  # True/False no son precios (bool hereda de int)
            raise ValueError(message)
        try:
            price = float(value)
        except (TypeError, ValueError):
            raise ValueError(message) from None
        if not math.isfinite(price) or price < 0:  # NaN/Infinity generarían JSON inválido
            raise ValueError(message)
        return round(price, 2)

    @staticmethod
    def _clean_stock(value: Any) -> int:
        message = "El stock debe ser un entero mayor o igual a 0"
        if isinstance(value, bool):
            raise ValueError(message)
        if isinstance(value, Number) and not float(value).is_integer():
            raise ValueError(message)  # 2.5 no se trunca en silencio a 2
        try:
            stock = int(value)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(message) from None
        if stock < 0:
            raise ValueError(message)
        return stock

    @staticmethod
    def _clean_description(value: Any) -> str:
        return str(value or "").strip()[:200]

    @staticmethod
    def _clean_emoji(value: Any) -> str:
        return (str(value or "").strip() or "📦")[:4]
