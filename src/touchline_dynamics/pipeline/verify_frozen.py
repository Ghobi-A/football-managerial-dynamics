"""Check that the frozen model code still matches ``docs/models/frozen_spec.json``.

Exits non-zero, listing each file, when any SHA-256 differs or a file is missing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

SPEC = Path("docs/models/frozen_spec.json")


def mismatches(spec: Path, root: Path) -> list[str]:
    """Paths in ``spec`` whose current SHA-256 under ``root`` differs from the frozen value."""
    frozen = json.loads(spec.read_text())["sha256"]
    bad = []
    for rel, expected in frozen.items():
        path = root / rel
        actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "missing"
        if actual != expected:
            bad.append(f"{rel}: expected {expected}, found {actual}")
    return bad


def main() -> None:
    """CLI: ``verify_frozen [--spec PATH] [--root DIR]``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, default=SPEC)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    bad = mismatches(args.spec, args.root)
    for line in bad:
        print(f"FROZEN HASH MISMATCH {line}", file=sys.stderr)
    if bad:
        sys.exit(1)
    print(f"All {len(json.loads(args.spec.read_text())['sha256'])} frozen files match.")


if __name__ == "__main__":
    main()
