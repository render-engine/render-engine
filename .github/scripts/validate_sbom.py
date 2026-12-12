#!/usr/bin/env python3
"""Validate the SBOM metadata in distributions built by ``uv build``.

Python-SBOM embeds a CycloneDX document in the wheel and writes the source
revision to the sdist. The wheel's SBOM is checked separately with
``python-sbom validate``; this script verifies both pieces of metadata are
present and describe the commit being built.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tarfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


def _one(paths: list[Path], description: str) -> Path:
    if len(paths) != 1:
        msg = f"expected exactly one {description}, found {len(paths)}"
        raise SystemExit(msg)
    return paths[0]


def _current_commit() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()


def _wheel_sbom(wheel: Path) -> tuple[str, dict[str, Any]]:
    with zipfile.ZipFile(wheel) as archive:
        sbom_files = [name for name in archive.namelist() if ".dist-info/sboms/" in name and name.endswith(".cdx.json")]
        if len(sbom_files) != 1:
            msg = f"expected one SBOM in {wheel.name}, found {len(sbom_files)}"
            raise SystemExit(msg)
        return sbom_files[0], json.loads(archive.read(sbom_files[0]))


def _check_wheel(wheel: Path, commit: str) -> str:
    sbom_file, sbom = _wheel_sbom(wheel)

    if sbom.get("bomFormat") != "CycloneDX":
        msg = f"{sbom_file} is not a CycloneDX SBOM"
        raise SystemExit(msg)

    vcs_urls = [
        reference.get("url", "")
        for reference in sbom.get("metadata", {}).get("component", {}).get("externalReferences", [])
        if reference.get("type") == "vcs"
    ]
    if not any(url.rstrip("/").endswith(f"/tree/{commit}") for url in vcs_urls):
        msg = f"{sbom_file} does not reference source revision {commit}"
        raise SystemExit(msg)

    return sbom_file


def _check_sdist(sdist: Path, commit: str) -> None:
    with tarfile.open(sdist, "r:gz") as archive:
        revision_files = [
            member for member in archive.getmembers() if PurePosixPath(member.name).name == ".python-sbom-revision"
        ]
        if len(revision_files) != 1:
            msg = f"expected one source revision in {sdist.name}, found {len(revision_files)}"
            raise SystemExit(msg)
        extracted = archive.extractfile(revision_files[0])
        if extracted is None:
            msg = f"could not read source revision from {sdist.name}"
            raise SystemExit(msg)
        revision = extracted.read().decode().strip()

    expected = f"node: {commit}"
    if revision != expected:
        msg = f"{sdist.name} records {revision!r}, expected {expected!r}"
        raise SystemExit(msg)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", nargs="?", type=Path, default=Path("dist"))
    parser.add_argument(
        "--commit",
        default=None,
        help="source revision the artifacts should record (defaults to git HEAD)",
    )
    args = parser.parse_args()

    commit = args.commit or _current_commit()
    wheel = _one(list(args.dist.glob("*.whl")), "wheel")
    sdist = _one(list(args.dist.glob("*.tar.gz")), "sdist")

    sbom_file = _check_wheel(wheel, commit)
    _check_sdist(sdist, commit)
    print(f"{wheel.name}: {sbom_file} references {commit}")
    print(f"{sdist.name}: source revision {commit} is present")


if __name__ == "__main__":
    main()
