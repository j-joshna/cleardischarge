"""Data loading: the synthetic dataset now, MIMIC-IV-Note once credentialed.

MIMIC-IV-Note (PhysioNet) requires CITI training and a signed data use
agreement. Never commit MIMIC text to a public repository, and do not send
it to external APIs unless the provider and setup comply with the PhysioNet
DUA (see PhysioNet's guidance on responsible LLM use).
"""

from __future__ import annotations

import csv
import gzip
import random
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC = ROOT / "data" / "synthetic_discharge_notes.jsonl"
MIMIC_DIR = ROOT / "data" / "mimic"  # git-ignored


def load_synthetic(path: Path = SYNTHETIC) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


_SECTION = re.compile(
    r"discharge instructions:?\s*(.+?)(?:\n\s*followup instructions|\n\s*follow-up instructions|\Z)",
    re.IGNORECASE | re.DOTALL,
)


def extract_instructions(discharge_text: str) -> str | None:
    """Pull the 'Discharge Instructions' section out of a full discharge summary."""
    m = _SECTION.search(discharge_text)
    return m.group(1).strip() if m else None


def _open(path: Path):
    path = Path(path)
    return gzip.open(path, "rt", encoding="utf-8") if path.suffix == ".gz" else open(path, encoding="utf-8")


def load_mimic_discharge(csv_path: str | Path, limit: int = 100, seed: int | None = None) -> list[dict]:
    """Load notes from MIMIC-IV-Note `note/discharge.csv.gz` (columns include note_id, text).

    With a seed, returns a random sample of `limit` notes instead of the first ones.
    Returned notes have no `critical_facts`; annotate them by hand (ideally with a
    clinician) in the same schema as the synthetic set before evaluation.
    """
    notes: list[dict] = []
    csv.field_size_limit(10**8)
    with _open(csv_path) as f:
        for row in csv.DictReader(f):
            section = extract_instructions(row["text"])
            if section:
                notes.append({"id": row["note_id"], "condition": None, "note": section,
                              "critical_facts": []})
            if seed is None and len(notes) >= limit:
                break
    if seed is not None:
        notes = random.Random(seed).sample(notes, min(limit, len(notes)))
    return notes


def load_annotated(path: str | Path) -> list[dict]:
    """Load hand-annotated real notes; skips any note with no critical facts yet."""
    with _open(path) as f:
        notes = [json.loads(line) for line in f if line.strip()]
    return [n for n in notes if n.get("critical_facts")]
