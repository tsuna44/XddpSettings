from datetime import datetime, timezone

from alert_dispatcher import AlertDispatcher
from device_registry import DeviceRegistry
from event_bus import EventBus, InMemoryTransport

FIXED_TIME = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


def make_env():
    registry = DeviceRegistry()
    registry.register("dev-1", "TH-100", labels=["floor-1", "lab"], threshold=50.0)
    registry.register("dev-2", "TH-100", labels=[], threshold=None)
    transport = InMemoryTransport()
    dispatcher = AlertDispatcher(registry, EventBus(transport), clock=lambda: FIXED_TIME)
    return registry, transport, dispatcher
