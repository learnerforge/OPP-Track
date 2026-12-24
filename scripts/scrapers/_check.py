"""Read-only source counts for the last approved published snapshot."""

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
from scripts.published_snapshot import resolve_published_snapshot

snapshot = resolve_published_snapshot(PROJECT_ROOT)
data = json.loads(snapshot.read_text(encoding="utf-8"))
sources = {}
for item in data:
    source = item.get("source", "Unknown")
    sources[source] = sources.get(source, 0) + 1

print(f"Published snapshot: {snapshot.name}")
print(f"Total items: {len(data)}")
print(f"Sources: {len(sources)}")
for source in sorted(sources):
    print(f"  {source}: {sources[source]}")
