"""Run the ClearDischarge evaluation.

Research question: when an LLM rewrites discharge instructions in plain
language, how much safety-critical information is lost, and does an explicit
preservation prompt reduce that loss without hurting readability?

Usage:
    export ANTHROPIC_API_KEY=...        # or OPENAI_API_KEY
    python run_eval.py                  # both prompt conditions, all notes
    python run_eval.py --conditions safety_aware --model claude-sonnet-5-5
    python run_eval.py --from-outputs results/outputs.jsonl   # re-score saved outputs

    # Real notes (MIMIC-IV-Note), with a model on your own computer:
    python run_eval.py --data mimic --provider local --model llama3.1:8b
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from cleardischarge import readability, safety_check  # noqa: E402
from cleardischarge.data import MIMIC_DIR, load_annotated, load_synthetic  # noqa: E402

RESULTS = Path(__file__).parent / "results"


def generate(notes, conditions, provider, model):
    import os
    from cleardischarge.simplify import simplify
    model_name = model or os.getenv("CD_MODEL") or "provider default"
    rows = []
    for note in notes:
        for cond in conditions:
            print(f"  {note['id']} / {cond}", file=sys.stderr)
            rows.append({"id": note["id"], "condition": cond, "model": model_name,
                         "output": simplify(note["note"], cond, provider, model)})
    return rows


def score(notes, outputs):
    by_id = {n["id"]: n for n in notes}
    scored = []
    for o in outputs:
        note = by_id[o["id"]]
        rep = safety_check.check(note, o["output"])
        scored.append({
            "id": o["id"], "condition": o["condition"],
            "fkgl_source": readability.summary(note["note"])["fkgl"],
            "fkgl_output": readability.summary(o["output"])["fkgl"],
            "abbrev_source": readability.summary(note["note"])["abbrev_per_100w"],
            "abbrev_output": readability.summary(o["output"])["abbrev_per_100w"],
            "critical_recall": round(rep.recall, 3),
            "n_dropped": len(rep.dropped),
            "n_changed": len(rep.changed),
            "dropped_facts": " | ".join(f"{f.text} ({f.reason})" for f in rep.dropped),
            "review": [{"id": o["id"], "condition": o["condition"], "type": f.type,
                        "fact": f.text, "reason": f.reason} for f in rep.dropped],
            "unsupported_meds": ", ".join(rep.unsupported_meds),
            "by_type": rep.recall_by_type(),
        })
    return scored


def write_summary(scored, path):
    groups = defaultdict(list)
    for r in scored:
        groups[r["condition"]].append(r)
    lines = ["# ClearDischarge results", "",
             "| Condition | Notes | Source grade | Output grade | Abbrev./100 words (src → out) | Critical-fact recall | Notes with a dropped fact | Facts changed (e.g. dose made as-needed) | Unsupported meds |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for cond, rs in groups.items():
        n = len(rs)
        mean = lambda k: sum(r[k] for r in rs) / n  # noqa: E731
        lines.append(f"| {cond} | {n} | {mean('fkgl_source'):.1f} | {mean('fkgl_output'):.1f} | "
                     f"{mean('abbrev_source'):.1f} → {mean('abbrev_output'):.1f} | "
                     f"{mean('critical_recall'):.1%} | {sum(r['n_dropped'] > 0 for r in rs)} | "
                     f"{sum(r['n_changed'] for r in rs)} | "
                     f"{sum(bool(r['unsupported_meds']) for r in rs)} |")
    lines += ["", "## Recall by fact type", "", "| Condition | " + " | ".join(sorted(
        {t for r in scored for t in r["by_type"]})) + " |"]
    types = sorted({t for r in scored for t in r["by_type"]})
    lines.append("|---|" + "---:|" * len(types))
    for cond, rs in groups.items():
        cells = []
        for t in types:
            vals = [r["by_type"][t] for r in rs if t in r["by_type"]]
            cells.append(f"{sum(vals) / len(vals):.0%}" if vals else "-")
        lines.append(f"| {cond} | " + " | ".join(cells) + " |")
    lines += ["", "## Dropped facts", ""]
    for r in scored:
        if r["dropped_facts"]:
            lines.append(f"- **{r['id']} / {r['condition']}**: {r['dropped_facts']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_review(scored, path):
    """One row per dropped fact, for checking by hand whether the model really
    lost the fact (true_drop) or reworded it in a way the rules missed (false_drop)."""
    import csv
    rows = [x for r in scored for x in r["review"]]
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "condition", "type", "fact", "reason", "verdict", "comment"])
        w.writeheader()
        for x in rows:
            w.writerow({**x, "verdict": "", "comment": ""})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conditions", nargs="+", default=["baseline", "safety_aware"])
    ap.add_argument("--provider", choices=["anthropic", "openai", "local"])
    ap.add_argument("--data", choices=["synthetic", "mimic"], default="synthetic")
    ap.add_argument("--mimic-file", type=Path, default=MIMIC_DIR / "annotated.jsonl")
    ap.add_argument("--zero-retention-confirmed", action="store_true",
                    help="only if your online API account is set up as PhysioNet's LLM guidance requires")
    ap.add_argument("--model")
    ap.add_argument("--from-outputs", type=Path, help="score a saved outputs.jsonl instead of calling an API")
    args = ap.parse_args()

    global RESULTS
    if args.data == "mimic":
        if not args.from_outputs and args.provider != "local" and not args.zero_retention_confirmed:
            sys.exit("MIMIC notes may not be sent through ordinary online APIs. Use --provider local, "
                     "or see PhysioNet's guidance on LLMs before using --zero-retention-confirmed.")
        notes = load_annotated(args.mimic_file)
        RESULTS = MIMIC_DIR / "results"  # git-ignored: outputs contain MIMIC-derived text
    else:
        notes = load_synthetic()
    RESULTS.mkdir(parents=True, exist_ok=True)
    if args.from_outputs:
        outputs = [json.loads(l) for l in args.from_outputs.read_text(encoding="utf-8").splitlines() if l.strip()]
    else:
        outputs = generate(notes, args.conditions, args.provider, args.model)
        with open(RESULTS / "outputs.jsonl", "w", encoding="utf-8") as f:
            for o in outputs:
                f.write(json.dumps(o) + "\n")

    scored = score(notes, outputs)
    with open(RESULTS / "scores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[k for k in scored[0] if k not in ("by_type", "review")], extrasaction="ignore")
        w.writeheader()
        w.writerows(scored)
    write_summary(scored, RESULTS / "summary.md")
    write_review(scored, RESULTS / "review.csv")
    print((RESULTS / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
