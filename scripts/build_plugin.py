# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Lukas Bofinger
"""Build a QGIS-installable plugin ZIP from an explicit file allowlist."""
import argparse
import configparser
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "kartier_suche"
FILES = ("__init__.py", "plugin.py", "metadata.txt", "icon.svg", "README.txt", "LICENSE")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    metadata = configparser.ConfigParser(interpolation=None)
    metadata.read(ROOT / PACKAGE / "metadata.txt", encoding="utf-8")
    version = metadata["general"]["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit("Invalid plugin version")
    args.output.mkdir(parents=True, exist_ok=True)
    target = args.output / f"layer-live-search-zoom-{version}.zip"
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for name in FILES:
            path = ROOT / PACKAGE / name
            if name.endswith(".py"):
                compile(path.read_text(encoding="utf-8"), str(path), "exec")
            archive.write(path, f"{PACKAGE}/{name}")
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == {f"{PACKAGE}/{name}" for name in FILES}
    print(target.resolve())


if __name__ == "__main__":
    main()
