#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "packaging==26.2",
#   "rich-click==1.9.8",
#   "rich==15.0.0",
# ]
# ///
"""Compute the next CalVer prerelease version. Pure function: version in, version out.

Versioning rules (current version vs. today), per issue #1192:
  - new year/month            -> reset to current YYYY.M.1a1
  - same YYYY.M, prerelease   -> bump the a/b serial, keep the letter
  - same YYYY.M, final        -> next minor, start at a1
Output is always a prerelease (a/b suffix). Only the new version is printed to
stdout; the workflow handles reading the latest tag and creating the release.

Use `uv run --script` so uv installs the inline deps below instead of the
surrounding project environment:

    uv run --script .github/scripts/publish_prerelease.py bump 2026.6.1b1
    uv run --script .github/scripts/publish_prerelease.py selftest
"""

import shlex
import subprocess
from datetime import date

import rich_click as click
from packaging.version import Version
from rich.console import Console
from rich.table import Table

console = Console(stderr=True)


def next_version(latest: Version, today: date, is_prerelease: bool) -> str:
    """Apply the issue #1192 rules. Always returns a prerelease string."""
    if (latest.major, latest.minor) != (today.year, today.month):
        return f"{today.year}.{today.month}.1{'a1' if is_prerelease else ''}"
    if latest.is_prerelease:
        letter, n = latest.pre  # ("a" | "b", N)
        return f"{today.year}.{today.month}.{latest.micro}{f'{letter}{n + 1}' if is_prerelease else ''}"
    return f"{today.year}.{today.month}.{latest.micro + 1}{'a1' if is_prerelease else ''}"


@click.group()
def cli() -> None:
    """Compute CalVer prerelease versions."""


@cli.command()
@click.argument("current")
@click.option("--release", "-r", type=click.BOOL, flag_value=False, default=True, required=False)
def bump(current: str, release: bool) -> None:
    """Print the next prerelease version after CURRENT (e.g. 2026.6.1b1)."""
    click.echo(next_version(Version(current), date.today(), is_prerelease=release))


@cli.command()
@click.argument("command")
@click.option("--release", "-r", type=click.BOOL, flag_value=False, default=True, required=False)
def bump_from_command(command: str, release: bool) -> None:
    """Execute the given command and then bump the result. Must output to JSON array of values"""
    cmd_output = subprocess.run(shlex.split(command), timeout=5, capture_output=True, text=True)
    current_version = max(map(Version, cmd_output.stdout.splitlines()))
    click.echo(next_version(current_version, date.today(), is_prerelease=release))


@cli.command()
def selftest() -> None:
    """Run offline checks of the version rules."""
    today = date(2026, 6, 17)
    cases = {
        "2026.6.1b1": "2026.6.1b2",  # continue beta serial
        "2026.6.1a1": "2026.6.1a2",  # continue alpha serial
        "2026.6.1a9": "2026.6.1a10",  # double-digit serial
        "2026.6.1b10": "2026.6.1b11",  # double-digit beta serial
        "2026.6.1": "2026.6.2a1",  # final -> next minor, a1
        "2026.6.10": "2026.6.11a1",  # double-digit minor final
        "2026.5.4a2": "2026.6.1a1",  # prior month -> reset to today
        "2025.12.3a4": "2026.6.1a1",  # prior year -> reset to today
    }
    release_cases = {
        "2026.6.1b1": "2026.6.1",  # From prerelease to release same month
        "2026.5.1a1": "2026.6.1",  # From prerelease previous month
        "2026.6.1": "2026.6.2",  # From release same month
        "2026.5.2": "2026.6.1",  # From release previous month
        "2025.12.4": "2026.6.1",  # From release previous year
        "2025.12.3b2": "2026.6.1",  # From prerelease previous year
    }
    table = Table(title=f"Version rules (today = {today})")
    table.add_column("result")
    table.add_column("latest", style="cyan")
    table.add_column("next")
    table.add_column("expected", style="dim")

    failures = 0
    for current, want in cases.items():
        got = next_version(Version(current), today, is_prerelease=True)
        ok = got == want
        failures += not ok
        result = "[green]✓ OK[/]" if ok else "[red]✗ FAIL[/]"
        table.add_row(result, current, f"[green]{got}[/]" if ok else f"[red]{got}[/]", want)

    for current, want in release_cases.items():
        got = next_version(Version(current), today, is_prerelease=False)
        ok = got == want
        failures += not ok
        result = "[green]✓ OK[/]" if ok else "[red]✗ FAIL[/]"
        table.add_row(result, current, f"[green]{got}[/]" if ok else f"[red]{got}[/]", want)

    console.print(table)
    if failures:
        raise click.ClickException(f"{failures} failure(s)")
    console.print("[bold green]ALL PASS[/]")


if __name__ == "__main__":
    cli()
