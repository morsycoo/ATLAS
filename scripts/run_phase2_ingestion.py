from __future__ import annotations

import argparse
import json
from pathlib import Path

from atlas.ingestion.workflows.canonical_ingestion import run_ingestion


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the ATLAS Phase 2 canonical ingestion workflow.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--run-id")
    args = parser.parse_args()
    result = run_ingestion(args.repo_root, output_root=args.output_root, run_id=args.run_id)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
