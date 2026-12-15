"""Isolated entrypoint until the foundation owner registers this domain."""
from app.main import app, registry, store
from .processor import register
register(registry, store)
