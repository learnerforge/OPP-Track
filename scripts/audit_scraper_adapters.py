"""Static, dependency-free audit of every Python scraper module."""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRAPER_ROOT = ROOT / "scripts" / "scrapers"


def _empty_return(node: ast.Return, empty_names: set[str]) -> bool:
    value = node.value
    return (
        isinstance(value, ast.List) and not value.elts
    ) or (
        isinstance(value, ast.Name) and value.id in empty_names
    )


def inspect_source(path: Path, source: str) -> dict[str, Any]:
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        return {
            "path": str(path),
            "parse_error": f"{exc.msg} at line {exc.lineno}",
            "adapter_functions": [],
            "silent_empty_returns": 0,
            "generic_exception_handlers": 0,
            "typed_outcome_contract": False,
            "http_clients": [],
            "pagination_signals": False,
            "primary_types": [],
            "risk": "critical",
        }

    adapter_functions = []
    silent_empty_returns = 0
    generic_exception_handlers = 0
    http_clients: set[str] = set()
    primary_types: set[str] = set()
    has_contract = False
    pagination_signals = False

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("scrape_"):
            adapter_functions.append(node.name)
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                if func.value.id in {"httpx", "requests"} and func.attr in {"get", "post", "request"}:
                    http_clients.add(func.value.id)
                if func.value.id in {"StealthyFetcher", "Fetcher"} and func.attr == "fetch":
                    http_clients.add("scrapling")
            if isinstance(func, ast.Name) and func.id in {"ScrapeResult", "ScrapePartial", "ScrapeBlocked", "ScrapeEmptyVerified"}:
                has_contract = True
            if isinstance(func, ast.Name) and func.id == "ScrapeItem":
                for keyword in node.keywords:
                    if keyword.arg == "type" and isinstance(keyword.value, ast.Constant) and isinstance(keyword.value.value, str):
                        primary_types.add(keyword.value.value)

        if isinstance(node, ast.Name) and node.id in {"ScrapeResult", "ScrapePartial", "ScrapeBlocked", "ScrapeEmptyVerified"}:
            has_contract = True
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            text = node.value.lower()
            if any(token in text for token in ("next_page", "nextpage", "next_cursor", "has_more", "pagination", "numberofpages")):
                pagination_signals = True

    for function in (n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
        empty_names: set[str] = set()
        for child in ast.walk(function):
            if isinstance(child, ast.Assign) and isinstance(child.value, ast.List) and not child.value.elts:
                for target in child.targets:
                    if isinstance(target, ast.Name):
                        empty_names.add(target.id)
            elif isinstance(child, ast.AnnAssign) and isinstance(child.value, ast.List) and not child.value.elts:
                if isinstance(child.target, ast.Name):
                    empty_names.add(child.target.id)

        for handler in (n for n in ast.walk(function) if isinstance(n, ast.ExceptHandler)):
            if isinstance(handler.type, ast.Name) and handler.type.id in {"Exception", "BaseException"}:
                generic_exception_handlers += 1
            elif isinstance(handler.type, ast.Tuple) and any(isinstance(x, ast.Name) and x.id in {"Exception", "BaseException"} for x in handler.type.elts):
                generic_exception_handlers += 1
            if any(_empty_return(ret, empty_names) for ret in ast.walk(handler) if isinstance(ret, ast.Return)):
                silent_empty_returns += 1

    if not adapter_functions:
        risk = "helper"
    elif silent_empty_returns:
        risk = "high"
    elif not has_contract:
        risk = "legacy-uninstrumented"
    else:
        risk = "instrumented"

    return {
        "path": str(path.relative_to(ROOT)) if path.is_absolute() else str(path),
        "parse_error": None,
        "adapter_functions": sorted(set(adapter_functions)),
        "silent_empty_returns": silent_empty_returns,
        "generic_exception_handlers": generic_exception_handlers,
        "typed_outcome_contract": has_contract,
        "http_clients": sorted(http_clients),
        "pagination_signals": pagination_signals,
        "primary_types": sorted(primary_types),
        "risk": risk,
    }


def build_report(root: Path = ROOT) -> dict[str, Any]:
    files = sorted((root / "scripts" / "scrapers").rglob("*.py"))
    results = [
        inspect_source(path, path.read_text(encoding="utf-8"))
        for path in files
        if path.name != "__init__.py"
    ]
    adapters = [row for row in results if row["adapter_functions"]]
    return {
        "schema_version": 1,
        "scraper_modules": len(results),
        "adapter_modules": len(adapters),
        "instrumented_adapter_modules": sum(row["risk"] == "instrumented" for row in adapters),
        "legacy_uninstrumented_adapter_modules": sum(row["risk"] == "legacy-uninstrumented" for row in adapters),
        "high_risk_adapter_modules": sum(row["risk"] == "high" for row in adapters),
        "silent_empty_return_sites": sum(row["silent_empty_returns"] for row in results),
        "modules": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write the full machine-readable report")
    parser.add_argument("--strict", action="store_true", help="fail if any adapter has silent empty returns")
    args = parser.parse_args(argv)
    report = build_report()
    print(
        "Scraper static audit: "
        f"{report['adapter_modules']} adapter modules / {report['scraper_modules']} modules; "
        f"{report['instrumented_adapter_modules']} instrumented; "
        f"{report['legacy_uninstrumented_adapter_modules']} legacy; "
        f"{report['high_risk_adapter_modules']} with silent-empty exception paths; "
        f"{report['silent_empty_return_sites']} silent-empty return sites."
    )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {args.output}")
    for row in report["modules"]:
        if row["adapter_functions"]:
            print(
                f"{row['risk']:>20}  {row['path']}  "
                f"entrypoints={','.join(row['adapter_functions'])}  "
                f"silent_empty={row['silent_empty_returns']}  "
                f"contract={row['typed_outcome_contract']}"
            )
    if args.strict and report["high_risk_adapter_modules"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
