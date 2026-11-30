"""Data loading: the synthetic dataset now, MIMIC-IV-Note once credentialed.

MIMIC-IV-Note (PhysioNet) requires CITI training and a signed data use
agreement. Never commit MIMIC text to a public repository, and do not send
it to external APIs unless the provider and setup comply with the PhysioNet
DUA (see PhysioNet's guidance on responsible LLM use).
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC = ROOT / "data" / "synthetic_discharge_notes.jsonl"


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


def load_mimic_discharge(csv_path: str | Path, limit: int = 100) -> list[dict]:
    """Load notes from MIMIC-IV-Note `discharge.csv` (columns include note_id, text).

    Returned notes have no `critical_facts`; annotate a sample by hand (or with
    clinician help) in the same schema as the synthetic set before evaluation.
    """
    notes: list[dict] = []
    csv.field_size_limit(10**8)
    with open(csv_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            section = extract_instructions(row["text"])
            if section:
                notes.append({"id": row["note_id"], "condition": None, "note": section,
                              "critical_facts": []})
            if len(notes) >= limit:
                break
    return notes
