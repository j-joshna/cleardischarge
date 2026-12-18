"""Pick a random sample of MIMIC-IV-Note discharge instructions to annotate.

Everything this script writes stays in data/mimic/, which git ignores.
Never commit MIMIC text, and never upload it to Kaggle, Colab or a chatbot.

    python prepare_mimic.py --csv data/mimic/note/discharge.csv.gz --n 50

Then open data/mimic/to_annotate.jsonl, add critical_facts to each note in the
same format as data/synthetic_discharge_notes.jsonl, and save it as
data/mimic/annotated.jsonl.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from cleardischarge.data import MIMIC_DIR, load_mimic_discharge  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, default=MIMIC_DIR / "note" / "discharge.csv.gz")
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=13)
    args = ap.parse_args()

    notes = load_mimic_discharge(args.csv, limit=args.n, seed=args.seed)
    MIMIC_DIR.mkdir(parents=True, exist_ok=True)
    out = MIMIC_DIR / "to_annotate.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for n in notes:
            f.write(json.dumps(n, ensure_ascii=False) + "\n")
    print(f"Wrote {len(notes)} notes to {out} (git-ignored). Seed {args.seed}.")


if __name__ == "__main__":
    main()
