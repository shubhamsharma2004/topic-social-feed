"""Vercel Function entry point. All /api/* requests are rewritten here."""

from backend.main import app

__all__ = ["app"]
