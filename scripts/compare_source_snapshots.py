from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load(path: Path) -> dict[str, dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    return {str(r.get("record_id")): r for r in value.get("records", []) if r.get("record_id")}


def signal(record: dict[str, Any]) -> str:
    return str(record.get("revision_id") or record.get("lastrevid") or record.get("sha1") or record.get("upload_timestamp") or record)


def compare(old: Path, new: Path) -> dict[str, Any]:
    before, after = load(old), load(new)
    new_ids = sorted(set(after) - set(before))
    missing_ids = sorted(set(before) - set(after))
    changed = sorted(k for k in set(before) & set(after) if signal(before[k]) != signal(after[k]))
    unchanged = sorted(k for k in set(before) & set(after) if signal(before[k]) == signal(after[k]))
    return {"new": new_ids, "missing": missing_ids, "changed": changed, "unchanged": unchanged}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.old, args.new), indent=2))


if __name__ == "__main__":
    main()
