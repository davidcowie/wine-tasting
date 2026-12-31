"""Shared event selection for the web app and analysis tools."""
import os

EVENT_ENV = "WINE_TASTING_EVENT"
DEFAULT_EVENT = "test3"


def get_event_name(override=None):
    """Resolve an explicit event, then the environment, then the default."""
    if override is not None:
        return override
    return os.environ.get(EVENT_ENV) or DEFAULT_EVENT
