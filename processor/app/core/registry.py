from collections.abc import Callable
from .errors import ProcessorError

class ProcessorRegistry:
    def __init__(self): self._items = {}
    def register(self, domain: str, operation: str, processor: Callable):
        key = (domain, operation)
        if key in self._items: raise ValueError("duplicate processor registration")
        self._items[key] = processor
    def resolve(self, domain: str, operation: str):
        try: return self._items[(domain, operation)]
        except KeyError: raise ProcessorError("PROCESSOR_NOT_FOUND", "No processor registered") from None
