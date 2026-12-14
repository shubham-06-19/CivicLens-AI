"""Flood-enabled private processor entry point; root processor registry stays owned by integration."""
from app.main import app, registry, store
from app.domains.flood.processor import register

register(registry, store)
