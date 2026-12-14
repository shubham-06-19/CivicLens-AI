"""Isolated Heat Compose app that adds the Heat handler to foundation endpoints."""
from app.main import app, registry
from .plugin import register

register(registry)
