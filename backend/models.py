"""Entidades del dominio."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class User:
    username: str
    password: str
    name: str

    def check_password(self, password: str) -> bool:
        import secrets
        return secrets.compare_digest(self.password, password)

    def to_public_dict(self) -> Dict[str, Any]:
        """Nunca exponemos la contraseña."""
        return {"username": self.username, "name": self.name}


@dataclass
class Product:
    name: str
    category: str
    price: float
    stock: int
    description: str = ""
    emoji: str = "📦"
    id: Optional[int] = None
    created_at: str = field(default_factory=now_iso)
    updated_at: Optional[str] = None

    LOW_STOCK_THRESHOLD = 5  # atributo de clase (no es campo del dataclass)

    @property
    def stock_status(self) -> str:
        if self.stock == 0:
            return "out"
        if self.stock <= self.LOW_STOCK_THRESHOLD:
            return "low"
        return "ok"

    @property
    def inventory_value(self) -> float:
        return round(self.price * self.stock, 2)

    def update(self, **changes: Any) -> None:
        for key, value in changes.items():
            if hasattr(self, key) and key not in ("id", "created_at"):
                setattr(self, key, value)
        self.updated_at = now_iso()

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["stock_status"] = self.stock_status
        return data
