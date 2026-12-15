"""Isolated Nutrition service entrypoint for integration before shared registration."""
from app.main import app, registry, store
from .processor import register

register(registry, store)
