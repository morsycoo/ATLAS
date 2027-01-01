from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from atlas.ingestion.workflows.incremental_sync import compare_records


def load(path: Path) -> dict[str, dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    return {str(r.get("record_id")): r for r in value.get("records", []) if r.get("record_id")}


def compare(old: Path, new: Path) -> dict[str, Any]:
    before, after = load(old), load(new)
    return compare_records(list(before.values()), list(after.values()), old_snapshot_id=str(old), new_snapshot_id=str(new))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.old, args.new), indent=2))


if __name__ == "__main__":
    main()
