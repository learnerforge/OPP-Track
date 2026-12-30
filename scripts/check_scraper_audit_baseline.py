"""Compare the live scraper AST audit with the reviewed debt baseline.

Existing adapter debt is reported but does not block every CI run. New adapters
must be evidence-aware, and existing adapters must not become riskier.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

RISK_RANK = {
    "instrumented": 0,
    "legacy-uninstrumented": 1,
    "high": 2,
    "critical": 3,
    "helper": -1,
}


def _module_map(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows = report.get("modules", [])
    return {
        str(row.get("path")): row
        for row in rows
        if row.get("adapter_functions") or row.get("entrypoints")
    }


def compare_reports(
    current: dict[str, Any], baseline: dict[str, Any]
) -> list[str]:
    """Return actionable regressions; an unchanged legacy baseline is allowed."""
    old = _module_map(baseline)
    new = _module_map(current)
    failures: list[str] = []

    for path, row in sorted(new.items()):
        risk = str(row.get("risk", "critical"))
        silent = int(row.get("silent_empty_returns", 0) or 0)
        contract = bool(
            row.get("typed_outcome_contract", row.get("contract", False))
        )

        if path not in old:
            if risk != "instrumented" or not contract:
                failures.append(
                    f"{path}: new adapter must use the evidence-aware contract "
                    f"(risk={risk}, contract={contract})"
                )
            if silent:
                failures.append(
                    f"{path}: new adapter introduces {silent} silent-empty return site(s)"
                )
            continue

        previous = old[path]
        previous_risk = str(previous.get("risk", "critical"))
        previous_silent = int(
            previous.get("silent_empty_returns", 0) or 0
        )
        previous_contract = bool(
            previous.get("typed_outcome_contract", previous.get("contract", False))
        )

        if RISK_RANK.get(risk, 3) > RISK_RANK.get(previous_risk, 3):
            failures.append(
                f"{path}: risk worsened from {previous_risk} to {risk}"
            )
        if silent > previous_silent:
            failures.append(
                f"{path}: silent-empty sites increased "
                f"from {previous_silent} to {silent}"
            )
        if previous_contract and not contract:
            failures.append(
                f"{path}: evidence-aware contract was removed"
            )

    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args(argv)

    current = json.loads(args.current.read_text(encoding="utf-8"))
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    failures = compare_reports(current, baseline)

    current_modules = _module_map(current)
    baseline_modules = _module_map(baseline)
    print(
        "Scraper audit baseline: "
        f"{len(current_modules)} current adapters, "
        f"{len(baseline_modules)} baseline adapters, "
        f"{len(failures)} regression(s)."
    )
    if failures:
        for failure in failures:
            print(f"::error::{failure}")
        return 1

    print(
        "No new scraper audit regressions. Existing baseline debt remains "
        "visible and is tracked for incremental migration."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
