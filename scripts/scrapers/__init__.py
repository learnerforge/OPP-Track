"""OPP-Track scraper package.

Core data models stay importable without installing browser/scraping extras.
Concrete adapters are loaded lazily when their public names are requested.
"""

from importlib import import_module

from .base import ScrapeItem, parse_deadline, clean_text, deduplicate

_ADAPTERS = {
    "scrape_devfolio": ".devfolio",
    "scrape_devpost": ".devpost",
    "scrape_unstop": ".unstop",
    "scrape_hackerearth": ".hackerearth",
    "scrape_internshala": ".internshala",
}

__all__ = [
    "ScrapeItem",
    "parse_deadline",
    "clean_text",
    "deduplicate",
    *_ADAPTERS,
]


def __getattr__(name: str):
    """Load an adapter only when a caller explicitly requests it."""
    module_name = _ADAPTERS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(module_name, __name__)
    value = getattr(module, name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(__all__))
