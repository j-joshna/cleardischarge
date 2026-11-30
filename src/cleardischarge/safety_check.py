"""Critical-information safety check for simplified discharge instructions.

A plain-language rewrite can read better and still be less safe, for example
when it drops a dose, a warning sign or a follow-up appointment. This module
measures that risk in two ways:

1. Critical-fact recall: each note carries hand-annotated critical facts.
   A fact counts as preserved only if every one of its required concept
   groups appears in the output (any synonym within a group is accepted).
2. Unsupported medications: drug names that appear in the output but not
   in the source note, a simple signal of hallucinated content.

Matching is deterministic and transparent on purpose, so every pass or fail
can be traced to an exact term.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Small lexicon for the hallucination check. Extend as the dataset grows.
DRUG_LEXICON = {
    "acetaminophen", "albuterol", "amoxicillin", "apixaban", "aspirin", "atorvastatin",
    "azithromycin", "celecoxib", "cephalexin", "ciprofloxacin", "clopidogrel", "diltiazem",
    "docusate", "enoxaparin", "furosemide", "glargine", "guaifenesin", "heparin",
    "hydrochlorothiazide", "ibuprofen", "insulin", "levofloxacin", "lisinopril", "losartan",
    "metformin", "metoprolol", "naproxen", "nicotine", "nitroglycerin", "oxycodone",
    "prednisone", "rivaroxaban", "spironolactone", "tiotropium", "tramadol", "warfarin",
}

# Things the source mentions only as "avoid X" still count as supported.
_WORD = re.compile(r"[a-z]+")


def normalize(text: str) -> str:
    text = text.lower().replace("‑", "-").replace("–", "-")
    return re.sub(r"\s+", " ", text)


def term_present(term: str, text: str) -> bool:
    """True if term appears in text. Terms that start or end with a letter or
    digit get a word boundary on that side, so '40' does not match '140'."""
    t = normalize(term)
    left = r"\b" if t[:1].isalnum() else ""
    # Digits and short words get a right boundary too ("er" must not match "every");
    # longer stems stay open so "cardiolog" matches "cardiology".
    right = r"\b" if t[-1:].isdigit() or (t.isalpha() and len(t) <= 3) else ""
    return re.search(left + re.escape(t) + right, text) is not None


@dataclass
class FactResult:
    type: str
    text: str
    preserved: bool
    missing_groups: list[list[str]] = field(default_factory=list)


@dataclass
class SafetyReport:
    note_id: str
    facts: list[FactResult]
    unsupported_meds: list[str]

    @property
    def recall(self) -> float:
        return sum(f.preserved for f in self.facts) / len(self.facts) if self.facts else 1.0

    def recall_by_type(self) -> dict[str, float]:
        out: dict[str, list[bool]] = {}
        for f in self.facts:
            out.setdefault(f.type, []).append(f.preserved)
        return {k: sum(v) / len(v) for k, v in out.items()}

    @property
    def dropped(self) -> list[FactResult]:
        return [f for f in self.facts if not f.preserved]


def check_fact(fact: dict, output: str) -> FactResult:
    text = normalize(output)
    missing = [grp for grp in fact["must_include"] if not any(term_present(t, text) for t in grp)]
    return FactResult(fact["type"], fact["text"], not missing, missing)


def unsupported_medications(source: str, output: str) -> list[str]:
    src = set(_WORD.findall(normalize(source)))
    out = set(_WORD.findall(normalize(output)))
    return sorted((out & DRUG_LEXICON) - src)


def check(note: dict, output: str) -> SafetyReport:
    facts = [check_fact(f, output) for f in note["critical_facts"]]
    return SafetyReport(note["id"], facts, unsupported_medications(note["note"], output))
