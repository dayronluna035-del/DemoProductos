"""Excepciones de la aplicación: cada una sabe su código HTTP."""
from __future__ import annotations

from typing import Any, Dict, Optional


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str, fields: Optional[Dict[str, str]] = None):
        super().__init__(message)
        self.message = message
        self.fields = fields or {}

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"error": self.message}
        if self.fields:
            payload["fields"] = self.fields
        return payload


class ValidationError(AppError):
    status_code = 422


class NotFoundError(AppError):
    status_code = 404


class AuthenticationError(AppError):
    status_code = 401
