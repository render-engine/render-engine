#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "python-sbom[validate]==0.5.0",
# ]
# ///
"""Validate the SBOMs in distributions built by ``uv build``.

Use `uv run --script` so uv installs Python-SBOM's validation dependencies
without adding them to the project environment:

    uv run --script .github/scripts/validate_sbom.py [dist]
"""

import subprocess
import sys
from pathlib import Path


def main() -> None:
    dist = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dist")
    result = subprocess.run(
        [sys.executable, "-m", "python_sbom", "validate", str(dist)],
        check=False,
    )
    if result.returncode:
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
