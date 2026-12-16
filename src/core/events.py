"""Small synchronous bus shared by gameplay and presentation."""
from collections import defaultdict

TRIGGER_MEME_POPUP = "TRIGGER_MEME_POPUP"


class EventBus:
    def __init__(self):
        self._listeners = defaultdict(list)

    def subscribe(self, event, fn):
        if fn not in self._listeners[event]:
            self._listeners[event].append(fn)

    def emit(self, event, payload=None, **fields):
        values = {**(payload or {}), **fields}
        for fn in tuple(self._listeners.get(event, ())):
            fn(**values)
