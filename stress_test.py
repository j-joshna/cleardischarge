"""Stress test for the safety checker. No API key needed.

Starts from the hand-written reference sheets (every critical fact kept) and
makes controlled edits to each medication line:

  Errors the checker should catch
    remove_line     the medication line is deleted
    as_needed       its schedule is replaced with "as needed"
    wrong_dose      its dose is doubled
    swap_dose       its dose is swapped with another medicine's dose

  Correct rewordings the checker should accept
    reword          schedule and units written in different everyday words

The current checker is compared with a naive version that only looks for
the words anywhere in the sheet. Results go to results/stress_test.md.

    python stress_test.py
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from cleardischarge import safety_check as sc  # noqa: E402
from cleardischarge.data import load_synthetic  # noqa: E402
from cleardischarge.reference import load_reference  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"

SCHEDULE = re.compile(
    r"once a day( at bedtime| with your evening meal| in the morning with food)?|twice a day( with \w+( and \w+)?)?"
    r"|every \d+( to \d+)? hours|one patch every day|once a day", re.I)

REWORDS = [  # (pattern, everyday rewording)
    (r"\btwice a day\b", "two times each day"),
    (r"\bonce a day\b", "one time each day"),
    (r"\bevery 8 hours\b", "every eight hours"),
    (r"\bevery 6 hours\b", "every six hours"),
    (r"\bevery 4 hours\b", "every four hours"),
    (r"\bat bedtime\b", "before you go to sleep"),
    (r"(\d) mg\b", r"\1 milligrams"),
]


def naive_check(fact: dict, sheet: str) -> bool:
    """The check without drug scoping, conflict terms or dose comparison."""
    text = sc.normalize(sheet)
    return all(any(sc.term_present(t, text) for t in g) for g in fact["must_include"])


def med_line(fact: dict, lines: list[str]) -> int | None:
    for i, line in enumerate(lines):
        low = line.lower()
        if any(re.search(r"\b" + re.escape(t), low) for t in fact["must_include"][0]) and \
                any(sc.term_present(t, sc.normalize(line)) for t in fact["must_include"][1]):
            return i
    return None


def dose_in(line: str) -> re.Match | None:
    return re.search(r"\b(\d[\d,]*)(?= ?(mg|mcg|units|puffs))", line)


def variants(note: dict, sheet: str):
    """Yield (kind, fact_text, edited_sheet, should_pass)."""
    lines = sheet.split("\n")
    meds = [f for f in note["critical_facts"] if f["type"] == "medication"]
    idx = {f["text"]: med_line(f, lines) for f in meds}
    for f in meds:
        i = idx[f["text"]]
        if i is None:
            continue
        line = lines[i]
        yield "remove_line", f["text"], "\n".join(lines[:i] + lines[i + 1:]), False
        if SCHEDULE.search(line) and "needed" not in line and "only" not in line:
            yield "as_needed", f["text"], "\n".join(lines[:i] + [SCHEDULE.sub("as needed", line, count=1)] + lines[i + 1:]), False
        d = dose_in(line)
        if d:
            new = str(int(d.group(1).replace(",", "")) * 2)
            yield "wrong_dose", f["text"], "\n".join(lines[:i] + [line[:d.start()] + new + line[d.end():]] + lines[i + 1:]), False
            for g in meds:
                j = idx[g["text"]]
                if g is f or j is None or j == i:
                    continue
                e = dose_in(lines[j])
                if e and e.group(1) != d.group(1):
                    swapped = list(lines)
                    swapped[i] = line[:d.start()] + e.group(1) + line[d.end():]
                    swapped[j] = lines[j][:e.start()] + d.group(1) + lines[j][e.end():]
                    yield "swap_dose", f["text"], "\n".join(swapped), False
                    break
        reworded = line
        for pat, rep in REWORDS:
            reworded = re.sub(pat, rep, reworded)
        if reworded != line:
            yield "reword", f["text"], "\n".join(lines[:i] + [reworded] + lines[i + 1:]), True


def main():
    notes = load_synthetic()
    ref = load_reference()
    tally = defaultdict(lambda: {"n": 0, "current": 0, "naive": 0})
    misses = []
    for note in notes:
        facts = {f["text"]: f for f in note["critical_facts"]}
        base = sc.check(note, ref[note["id"]])
        assert base.recall == 1.0, (note["id"], [f.text for f in base.dropped])
        for kind, ftext, sheet, should_pass in variants(note, ref[note["id"]]):
            fact = facts[ftext]
            cur = sc.check_fact(fact, sheet).preserved
            nai = naive_check(fact, sheet)
            t = tally[kind]
            t["n"] += 1
            t["current"] += cur == should_pass
            t["naive"] += nai == should_pass
            if cur != should_pass:
                misses.append((kind, note["id"], ftext, sc.check_fact(fact, sheet).reason or "passed"))

    order = ["remove_line", "as_needed", "wrong_dose", "swap_dose", "reword"]
    label = {"remove_line": "Medication line removed", "as_needed": "Schedule changed to \"as needed\"",
             "wrong_dose": "Dose doubled", "swap_dose": "Doses swapped between two medicines",
             "reword": "Correct rewording (should pass)"}
    out = ["# Checker stress test", "",
           "Each row edits one medication on the hand-written reference sheets. "
           "For errors, the score is how often the check flags the fact; for correct rewordings, how often it accepts it.", "",
           "| Edit | Cases | Current check | Naive check (words anywhere) |", "|---|---:|---:|---:|"]
    for k in order:
        t = tally[k]
        if t["n"]:
            out.append(f"| {label[k]} | {t['n']} | {t['current'] / t['n']:.0%} | {t['naive'] / t['n']:.0%} |")
    out += ["", "## Cases the current check gets wrong", ""]
    out += [f"- {k} / {nid}: {ft} ({why})" for k, nid, ft, why in misses] or ["- none"]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "stress_test.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
