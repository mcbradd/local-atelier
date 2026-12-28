"""Shared paths for the evaluator-released observations and private inference cache."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path(os.environ.get("ATELIER_CAPTURE_WORK", ROOT / ".local/realtime/work"))
TRACKING = Path(os.environ.get("ATELIER_CAPTURE_TRACKING", ROOT / ".local/realtime/tracking"))


def observations(slug):
    paths = {}
    for folder in (ROOT / ".local/realtime/calibration" / slug, TRACKING / slug):
        manifest = folder / "indices.json"
        if manifest.exists():
            indices = json.loads(manifest.read_text(encoding="utf-8-sig"))
            for i in indices:
                paths[i] = folder / f"{i:04}.png"
    if not paths:
        raise ValueError(f"No released views for {slug}")
    return paths
