"""Water-specific processor entrypoint; shared API and registry stay untouched."""
from app.main import app, registry
from app.domains.water.processor import process_water

registry.register("water", "analysis", process_water)
