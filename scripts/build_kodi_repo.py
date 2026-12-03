#!/usr/bin/env python3
"""Build Kodi repository metadata and versioned ZIP directories."""
from __future__ import annotations

import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATTERN = "plugin.*-*.zip"
REPO_ID = "repository.carbonx"
REPO_MANIFEST = ROOT / REPO_ID / "addon.xml"
OUTPUT_DIR = ROOT / "zips"


def version_key(value: str) -> tuple:
    parts = re.findall(r"\d+|[A-Za-z]+", value)
    return tuple((0, int(p)) if p.isdigit() else (1, p.lower()) for p in parts)


def addon_manifest_from_zip(archive_path: Path) -> tuple[ET.Element, str]:
    with zipfile.ZipFile(archive_path) as archive:
        candidates = [
            name for name in archive.namelist()
            if name.endswith("/addon.xml") or name == "addon.xml"
        ]
        if not candidates:
            raise ValueError(f"{archive_path.name}: no addon.xml found")
        candidates.sort(key=lambda name: (name.count("/"), len(name)))
        manifest_path = candidates[0]
        root = ET.fromstring(archive.read(manifest_path))
        addon_id = root.attrib.get("id", "")
        version = root.attrib.get("version", "")
        if not addon_id or not version:
            raise ValueError(f"{archive_path.name}: addon.xml needs id and version")
        if manifest_path != "addon.xml" and manifest_path.split("/")[0] != addon_id:
            raise ValueError(
                f"{archive_path.name}: ZIP root folder must be '{addon_id}/', "
                f"found '{manifest_path.split('/')[0]}/'"
            )
        expected = f"{addon_id}-{version}.zip"
        if archive_path.name != expected:
            raise ValueError(f"{archive_path.name}: expected filename {expected}")
        return root, manifest_path


def main() -> int:
    if not REPO_MANIFEST.is_file():
        raise FileNotFoundError(f"Missing {REPO_MANIFEST}")

    repo_root = ET.parse(REPO_MANIFEST).getroot()
    if repo_root.attrib.get("id") != REPO_ID:
        raise ValueError(f"{REPO_MANIFEST} must declare id='{REPO_ID}'")

    source_archives = sorted(ROOT.glob(SOURCE_PATTERN))
    if not source_archives:
        raise FileNotFoundError(f"No source archives matching {SOURCE_PATTERN}")

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True)

    latest: dict[str, tuple[tuple, ET.Element]] = {}
    for archive_path in source_archives:
        addon_root, manifest_path = addon_manifest_from_zip(archive_path)
        addon_id = addon_root.attrib["id"]
        version = addon_root.attrib["version"]

        addon_dir = OUTPUT_DIR / addon_id
        addon_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(archive_path, addon_dir / archive_path.name)

        with zipfile.ZipFile(archive_path) as archive:
            root_prefix = "" if manifest_path == "addon.xml" else manifest_path.rsplit("/", 1)[0] + "/"
            (addon_dir / "addon.xml").write_bytes(archive.read(manifest_path))

            # Copy declared repository artwork using paths from addon.xml.
            assets = addon_root.find(".//assets")
            if assets is not None:
                for asset in assets:
                    if not asset.text or not asset.text.strip():
                        continue
                    relative = PurePosixPath(asset.text.strip())
                    if relative.is_absolute() or ".." in relative.parts:
                        raise ValueError(f"{addon_id}: unsafe asset path {relative}")
                    source_name = root_prefix + relative.as_posix()
                    if source_name in archive.namelist():
                        target = addon_dir.joinpath(*relative.parts)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(archive.read(source_name))

        key = version_key(version)
        if addon_id not in latest or key > latest[addon_id][0]:
            latest[addon_id] = (key, addon_root)

    repo_dir = OUTPUT_DIR / REPO_ID
    repo_dir.mkdir(parents=True, exist_ok=True)
    repo_manifest_bytes = REPO_MANIFEST.read_bytes()
    (repo_dir / "addon.xml").write_bytes(repo_manifest_bytes)

    repo_zip_name = f"{REPO_ID}-{repo_root.attrib['version']}.zip"
    repo_zip_path = repo_dir / repo_zip_name
    with zipfile.ZipFile(repo_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{REPO_ID}/addon.xml", repo_manifest_bytes)
        icon = ROOT / REPO_ID / "icon.png"
        if icon.is_file():
            archive.write(icon, f"{REPO_ID}/icon.png")

    latest[REPO_ID] = (version_key(repo_root.attrib["version"]), repo_root)

    catalogue = ET.Element("addons")
    for addon_id in sorted(latest):
        catalogue.append(latest[addon_id][1])
    ET.indent(catalogue, space="  ")
    xml_bytes = ET.tostring(catalogue, encoding="utf-8", xml_declaration=True)
    (ROOT / "addons.xml").write_bytes(xml_bytes)
    checksum = hashlib.md5(xml_bytes).hexdigest()
    (ROOT / "addons.xml.md5").write_text(checksum + "\n", encoding="ascii")

    print(f"Built catalogue with {len(latest)} add-ons:")
    for addon_id in sorted(latest):
        print(f" - {addon_id}")
    print(f"Repository installer: zips/{REPO_ID}/{repo_zip_name}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
