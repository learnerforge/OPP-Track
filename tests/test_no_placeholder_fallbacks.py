"""Prevent source adapters from inventing generic listings when parsing fails."""

import ast
import unittest
from pathlib import Path

SCRAPERS_DIR = Path(__file__).resolve().parents[1] / "scripts" / "scrapers"


def is_empty_items_guard(test: ast.expr) -> bool:
    return (
        isinstance(test, ast.UnaryOp)
        and isinstance(test.op, ast.Not)
        and isinstance(test.operand, ast.Name)
        and test.operand.id == "items"
    )


def appends_scrape_item(block: list[ast.stmt]) -> bool:
    for statement in block:
        for node in ast.walk(statement):
            if not isinstance(node, ast.Call):
                continue
            if not isinstance(node.func, ast.Attribute) or node.func.attr != "append":
                continue
            if not isinstance(node.func.value, ast.Name) or node.func.value.id != "items":
                continue
            if any(
                isinstance(child, ast.Call)
                and isinstance(child.func, ast.Name)
                and child.func.id == "ScrapeItem"
                for arg in node.args
                for child in ast.walk(arg)
            ):
                return True
            # Also catch item = ScrapeItem(...); items.append(item).
            if any(
                isinstance(child, ast.Call)
                and isinstance(child.func, ast.Name)
                and child.func.id == "ScrapeItem"
                for child in ast.walk(statement)
            ):
                return True
    return False


class NoPlaceholderFallbackTests(unittest.TestCase):
    def test_empty_scrape_does_not_create_generic_opportunity(self):
        violations = []
        for path in sorted(SCRAPERS_DIR.glob("*.py")):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except SyntaxError as exc:
                violations.append(f"{path.name}: syntax error: {exc}")
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.If) and is_empty_items_guard(node.test):
                    if appends_scrape_item(node.body):
                        violations.append(f"{path.name}:{node.lineno}")
        self.assertEqual(
            violations,
            [],
            "Empty scraper results must be empty_unverified, not synthetic listings: "
            + ", ".join(violations),
        )


if __name__ == "__main__":
    unittest.main()
