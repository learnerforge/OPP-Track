"""
OPP-Track scraper package.

Base data-contract helpers load eagerly. Network scraper modules are imported
lazily so validation, migration and test tools do not need scraper-only
dependencies such as httpx or Scrapling installed.
"""
from __future__ import annotations

from importlib import import_module
from typing import Any

from .base import ScrapeItem, parse_deadline, clean_text, deduplicate

_LAZY_SCRAPERS = {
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
    *_LAZY_SCRAPERS.keys(),
]

def __getattr__(name: str) -> Any:
    module_name = _LAZY_SCRAPERS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(module_name, __name__)
    value = getattr(module, name)
    globals()[name] = value
    return value
