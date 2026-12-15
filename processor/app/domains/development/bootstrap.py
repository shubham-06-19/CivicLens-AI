"""Integration entry point. Register this plugin in the shared processor bootstrap."""
from app.main import app, registry
from .processor import register_development

register_development(registry)
