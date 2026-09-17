#!/usr/bin/env python3
"""Download, reassemble, and verify the BONE++ v1.0.0 HDF5 files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path


REPOSITORY = "hjhj-2008/BONE_plus"
DEFAULT_TAG = "v1.0.0"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def release_assets(tag: str) -> dict[str, str]:
    url = f"https://api.github.com/repos/{REPOSITORY}/releases/tags/{tag}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "BONE-plus-downloader",
        },
    )
    with urllib.request.urlopen(request) as response:
        payload = json.load(response)
    return {asset["name"]: asset["browser_download_url"] for asset in payload["assets"]}


def download(url: str, destination: Path, expected_bytes: int, expected_hash: str) -> None:
    if destination.is_file() and destination.stat().st_size == expected_bytes:
        if sha256(destination) == expected_hash:
            print(f"Verified existing asset: {destination.name}")
            return

    temporary = destination.with_suffix(destination.suffix + ".download")
    existing = temporary.stat().st_size if temporary.exists() else 0
    headers = {"User-Agent": "BONE-plus-downloader"}
    if existing:
        headers["Range"] = f"bytes={existing}-"

    request = urllib.request.Request(url, headers=headers)
    try:
        response = urllib.request.urlopen(request)
    except urllib.error.HTTPError as error:
        if error.code == 416 and existing == expected_bytes:
            response = None
        else:
            raise

    if response is not None:
        append = existing > 0 and getattr(response, "status", None) == 206
        if existing and not append:
            existing = 0
        mode = "ab" if append else "wb"
        with response, temporary.open(mode) as output:
            shutil.copyfileobj(response, output, length=8 * 1024 * 1024)

    if temporary.stat().st_size != expected_bytes:
        raise RuntimeError(
            f"Incomplete download for {destination.name}: "
            f"{temporary.stat().st_size} != {expected_bytes} bytes"
        )
    if sha256(temporary) != expected_hash:
        raise RuntimeError(f"SHA-256 mismatch for {destination.name}")
    os.replace(temporary, destination)
    print(f"Downloaded and verified: {destination.name}")


def assemble(final_path: Path, parts: list[Path], expected_bytes: int, expected_hash: str) -> None:
    if final_path.is_file() and final_path.stat().st_size == expected_bytes:
        if sha256(final_path) == expected_hash:
            print(f"Verified existing HDF5 file: {final_path.name}")
            return

    temporary = final_path.with_suffix(final_path.suffix + ".assembling")
    with temporary.open("wb") as output:
        for part in parts:
            with part.open("rb") as input_handle:
                shutil.copyfileobj(input_handle, output, length=8 * 1024 * 1024)
    if temporary.stat().st_size != expected_bytes or sha256(temporary) != expected_hash:
        temporary.unlink(missing_ok=True)
        raise RuntimeError(f"Reassembled file failed verification: {final_path.name}")
    os.replace(temporary, final_path)
    print(f"Reassembled and verified: {final_path.name}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data"), help="Output directory")
    parser.add_argument("--keep-parts", action="store_true", help="Keep downloaded multipart assets")
    args = parser.parse_args()

    repository_root = Path(__file__).resolve().parents[1]
    manifest = json.loads((repository_root / "release_manifest.json").read_text(encoding="utf-8"))
    tag = manifest.get("release_tag", DEFAULT_TAG)
    assets = release_assets(tag)
    args.output.mkdir(parents=True, exist_ok=True)
    parts_dir = args.output / ".release_parts"
    parts_dir.mkdir(exist_ok=True)

    for filename, file_info in manifest["files"].items():
        part_paths = []
        for part_info in file_info["parts"]:
            asset_name = part_info["asset"]
            if asset_name not in assets:
                raise RuntimeError(f"Release asset is missing: {asset_name}")
            direct_file = len(file_info["parts"]) == 1 and asset_name == filename
            destination = args.output / filename if direct_file else parts_dir / asset_name
            download(
                assets[asset_name],
                destination,
                int(part_info["bytes"]),
                part_info["sha256"],
            )
            part_paths.append(destination)

        if len(file_info["parts"]) > 1:
            assemble(
                args.output / filename,
                part_paths,
                int(file_info["bytes"]),
                file_info["sha256"],
            )
            if not args.keep_parts:
                for part_path in part_paths:
                    part_path.unlink(missing_ok=True)

    if not args.keep_parts:
        try:
            parts_dir.rmdir()
        except OSError:
            pass
    print(f"BONE++ dataset is ready in: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
