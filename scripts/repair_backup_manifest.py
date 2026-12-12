"""Make an existing R6 SHA256SUMS manifest relocatable without changing digests."""
from __future__ import annotations

import argparse
import hashlib
import shutil
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("backup", type=Path)
    args = parser.parse_args()
    backup = args.backup.resolve()
    source = backup / "SHA256SUMS"
    original = backup / "SHA256SUMS.original"
    if not source.is_file():
        raise SystemExit(f"missing manifest: {source}")
    if not original.exists():
        shutil.copy2(source, original)

    entries: list[tuple[str, str]] = []
    for line in original.read_text().splitlines():
        if not line.strip():
            continue
        digest, relative = line.split("  ", 1)
        relative_path = Path(relative)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise SystemExit(f"non-relocatable entry: {relative}")
        target = backup / relative_path
        if not target.is_file():
            raise SystemExit(f"missing manifest target: {relative}")
        actual = sha256(target)
        if actual != digest:
            raise SystemExit(f"digest changed: {relative}")
        entries.append((digest, relative_path.as_posix()))

    source.write_text("".join(f"{digest}  {relative}\n" for digest, relative in entries))
    print(f"PASS: {len(entries)} portable entries; original preserved at {original}")


if __name__ == "__main__":
    main()
