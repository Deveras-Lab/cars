#!/usr/bin/env python3
"""Fetch or register the CaRSLIB instance archive with provenance."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import shutil
import sys
from time import sleep
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
import zipfile


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PAGE_URL = "https://www.dimap.ufrn.br/lae/en/projects/CaRS.php"
DEFAULT_ZIP_URL = "https://www.dimap.ufrn.br/lae/downloads/Instancias-CaRS.zip"
WAYBACK_ZIP_URL = (
    "https://web.archive.org/web/20250621005338/"
    "https://www.dimap.ufrn.br/lae/downloads/Instancias-CaRS.zip"
)
DEFAULT_EXISTING_ZIP = ROOT / "data" / "raw" / "Instancias-CaRS.zip"
DEFAULT_RAW_DIR = ROOT / "data" / "raw" / "carslib"
DEFAULT_MANIFEST = ROOT / "data" / "manifests" / "downloads.csv"
USER_AGENT = "GraphOptimization-CaRS-Reproduction/1.0"


@dataclass(frozen=True)
class ManifestRow:
    artifact_id: str
    source_kind: str
    url: str
    local_path: str
    sha256: str
    size_bytes: int
    retrieved_at_utc: str
    status: str
    notes: str


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    raw_dir = Path(args.raw_dir)
    manifest_path = Path(args.manifest)
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    rows: list[ManifestRow] = []
    page_path = raw_dir / "CaRS.php.html"
    zip_path = raw_dir / "Instancias-CaRS.zip"

    if not args.offline:
        try:
            _download(args.page_url, page_path, args.retries, args.timeout_s)
            rows.append(_row("official_page", "official_page", args.page_url, page_path, "ok", "downloaded"))
        except Exception as error:  # noqa: BLE001 - provenance should capture the exact failure text.
            rows.append(
                _failed_row(
                    "official_page",
                    "official_page",
                    args.page_url,
                    page_path,
                    f"failed: {error}",
                )
            )

        try:
            _download(args.zip_url, zip_path, args.retries, args.timeout_s)
            rows.append(_row("Instancias-CaRS.zip", "official_zip", args.zip_url, zip_path, "ok", "downloaded"))
        except Exception as error:  # noqa: BLE001
            rows.append(
                _failed_row(
                    "Instancias-CaRS.zip",
                    "official_zip",
                    args.zip_url,
                    zip_path,
                    f"failed: {error}",
                )
            )

    if not zip_path.exists() and args.try_wayback and not args.offline:
        try:
            _download(args.wayback_zip_url, zip_path, args.retries, args.timeout_s)
            rows.append(
                _row(
                    "Instancias-CaRS.zip",
                    "wayback_zip",
                    args.wayback_zip_url,
                    zip_path,
                    "ok",
                    "downloaded after official source failure",
                )
            )
        except Exception as error:  # noqa: BLE001
            rows.append(
                _failed_row(
                    "Instancias-CaRS.zip",
                    "wayback_zip",
                    args.wayback_zip_url,
                    zip_path,
                    f"failed: {error}",
                )
            )

    existing_zip = Path(args.existing_zip)
    if not zip_path.exists() and existing_zip.exists():
        shutil.copy2(existing_zip, zip_path)
        rows.append(
            _row(
                "Instancias-CaRS.zip",
                "local_fallback_zip",
                existing_zip.as_posix(),
                zip_path,
                "ok",
                "copied from existing preserved local archive",
            )
        )

    if not zip_path.exists():
        _write_manifest(manifest_path, rows)
        raise SystemExit(
            "Instancias-CaRS.zip is unavailable; manifest records attempted sources"
        )

    rows.extend(_nested_zip_rows(zip_path, raw_dir))
    _write_manifest(manifest_path, rows)
    print(f"wrote {len(rows)} rows to {_relative(manifest_path)}")
    return 0


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--page-url", default=DEFAULT_PAGE_URL)
    parser.add_argument("--zip-url", default=DEFAULT_ZIP_URL)
    parser.add_argument("--wayback-zip-url", default=WAYBACK_ZIP_URL)
    parser.add_argument("--existing-zip", default=str(DEFAULT_EXISTING_ZIP))
    parser.add_argument("--raw-dir", default=str(DEFAULT_RAW_DIR))
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--timeout-s", type=float, default=30.0)
    parser.add_argument("--try-wayback", action="store_true")
    parser.add_argument("--offline", action="store_true", help="skip network and register an existing local ZIP")
    return parser.parse_args(argv)


def _download(url: str, destination: Path, retries: int, timeout_s: float) -> None:
    if retries < 1:
        raise ValueError("retries must be at least 1")
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            request = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(request, timeout=timeout_s) as response:  # noqa: S310 - URL is user-configurable by design.
                destination.parent.mkdir(parents=True, exist_ok=True)
                with destination.open("wb") as handle:
                    shutil.copyfileobj(response, handle)
            return
        except (HTTPError, URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt < retries:
                sleep(min(2 ** (attempt - 1), 8))
    assert last_error is not None
    raise last_error


def _row(
    artifact_id: str,
    source_kind: str,
    url: str,
    local_path: Path,
    status: str,
    notes: str,
) -> ManifestRow:
    digest, size = _file_digest(local_path)
    return ManifestRow(
        artifact_id=artifact_id,
        source_kind=source_kind,
        url=url,
        local_path=_relative(local_path),
        sha256=digest,
        size_bytes=size,
        retrieved_at_utc=_now_utc(),
        status=status,
        notes=notes,
    )


def _failed_row(
    artifact_id: str,
    source_kind: str,
    url: str,
    local_path: Path,
    notes: str,
) -> ManifestRow:
    return ManifestRow(
        artifact_id=artifact_id,
        source_kind=source_kind,
        url=url,
        local_path=_relative(local_path),
        sha256="",
        size_bytes=0,
        retrieved_at_utc=_now_utc(),
        status="failed",
        notes=notes,
    )


def _nested_zip_rows(zip_path: Path, raw_dir: Path) -> list[ManifestRow]:
    rows: list[ManifestRow] = []
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.infolist():
            if member.is_dir() or not member.filename.lower().endswith(".zip"):
                continue
            target = raw_dir / Path(member.filename).name
            with archive.open(member) as source, target.open("wb") as destination:
                shutil.copyfileobj(source, destination)
            rows.append(
                _row(
                    Path(member.filename).name,
                    "nested_zip",
                    f"{zip_path.as_posix()}::{member.filename}",
                    target,
                    "ok",
                    "extracted without modifying parent archive",
                )
            )
    return rows


def _write_manifest(path: Path, rows: list[ManifestRow]) -> None:
    fieldnames = list(ManifestRow.__dataclass_fields__)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def _file_digest(path: Path) -> tuple[str, int]:
    digest = sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return digest.hexdigest(), size


def _relative(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


if __name__ == "__main__":
    raise SystemExit(main())
