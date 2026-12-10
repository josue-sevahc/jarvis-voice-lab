from pathlib import Path
import json
import os
import tempfile

ROOT = Path(__file__).resolve().parents[2]

def inside(path: str | Path, area: str | None = None) -> Path:
    base = (ROOT / area).resolve() if area else ROOT
    target = Path(path)
    target = (ROOT / target).resolve() if not target.is_absolute() else target.resolve()
    if not target.is_relative_to(base) or target == base:
        raise ValueError(f"Path outside allowed area: {area or 'workspace'}")
    return target

def atomic_json(path: Path, value):
    path = inside(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".write-")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)

def read_json(path: Path, default=None):
    return json.loads(path.read_text()) if path.exists() else default
