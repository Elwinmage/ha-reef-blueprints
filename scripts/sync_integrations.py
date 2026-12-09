#!/usr/bin/env python3
"""Copy the generated blueprints into the integrations that install them.

Since the integrations install their blueprints themselves (each one ships
them in ``custom_components/<domain>/blueprints``), every blueprint of this
repository belongs to one integration. Run from this repository, with the
integrations checked out next to it (as for regen.sh), after the generators:

    python3 scripts/sync_integrations.py          # copy
    python3 scripts/sync_integrations.py --check  # fail if a copy differs
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "blueprints" / "automation"

# Blueprint -> (repository, domain) of the integration shipping it
OWNERS: dict[str, tuple[str, str]] = {
    "reef_heater_test": ("ha-reefbeat-component", "redsea"),
    "reef_relay_watch": ("ha-reefbeat-component", "redsea"),
    "reef_maintenance_notify": ("ha-reef-maintenance-component", "reef_maintenance"),
}


def main(argv: list[str]) -> int:
    check = "--check" in argv
    status = 0
    for path in sorted(SOURCE.glob("*.yaml")):
        name = path.name.split(".")[0]
        if name not in OWNERS:
            print(f"no integration ships {path.name}: add it to OWNERS")
            status = 1
            continue
        repo, domain = OWNERS[name]
        folder = ROOT.parent / repo / "custom_components" / domain
        if not folder.is_dir():
            print(f"skipped {path.name}: {folder} not checked out")
            continue
        target = folder / "blueprints" / path.name
        data = path.read_bytes()
        if target.is_file() and target.read_bytes() == data:
            continue
        if check:
            print(f"out of date: {target}")
            status = 1
            continue
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
        print(f"written {target}")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
