from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    args = parser.parse_args()
    root = args.data_root
    silver = read_jsonl(root / "silver" / "canonical.jsonl")
    rights = read_jsonl(root / "quarantine" / "rights" / "canonical.jsonl")
    validation = read_jsonl(root / "quarantine" / "validation" / "canonical.jsonl")
    failures = read_jsonl(root / "failures" / "canonical.jsonl")
    output = {
        "silver": len(silver),
        "rights_quarantine": len(rights),
        "validation_quarantine": len(validation),
        "failures": len(failures),
        "silver_by_source": dict(Counter(r.get("source_id") for r in silver)),
        "quarantine_by_source": dict(Counter(r.get("source_id") for r in rights + validation)),
        "failure_by_code": dict(Counter(r.get("error_code") for r in failures)),
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
