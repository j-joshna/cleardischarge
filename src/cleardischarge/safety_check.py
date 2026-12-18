"""Critical-information safety check for simplified discharge instructions.

A plain-language rewrite can read better and still be less safe, for example
when it drops a dose, a warning sign or a follow-up appointment. This module
measures that risk in two ways:

1. Critical-fact recall: each note carries hand-annotated critical facts.
   A fact counts as preserved only if every one of its required concept
   groups appears in the output (any synonym within a group is accepted).
   For medications, the drug, dose and timing must all appear together, in
   the part of the text about that drug, and none of the fact's conflicting
   terms may appear there. "Twice a day" passes; "as needed" in place of
   a scheduled dose fails as a changed fact.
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


def normalize_lines(text: str) -> str:
    """Like normalize, but keeps line breaks so list items stay apart."""
    text = text.lower().replace("‑", "-").replace("–", "-").replace("\r", "")
    return re.sub(r"[ \t]+", " ", text)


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
    conflicts: list[str] = field(default_factory=list)

    @property
    def reason(self) -> str:
        if self.conflicts:
            return "changed: " + ", ".join(self.conflicts)
        if self.missing_groups:
            return "missing: " + ", ".join(g[0] for g in self.missing_groups)
        return ""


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

    @property
    def changed(self) -> list[FactResult]:
        return [f for f in self.facts if f.conflicts]


SCOPE_CHARS = 220
_BREAK = re.compile(r"\n\s*\n|\n#")


def drug_scopes(drug_terms: list[str], output: str) -> list[str]:
    """Pieces of the output that talk about one drug: from each mention of it
    up to the next different drug, a blank line or heading, or SCOPE_CHARS."""
    own = {w for t in drug_terms for w in _WORD.findall(normalize(t))}
    others = DRUG_LEXICON - own
    scopes = []
    for term in drug_terms:
        t = normalize(term)
        for m in re.finditer(r"\b" + re.escape(t), output):
            piece = output[m.start(): m.start() + SCOPE_CHARS]
            brk = _BREAK.search(piece)
            if brk:
                piece = piece[: brk.start()]
            for w in _WORD.finditer(piece):
                if w.start() > len(t) and w.group() in others:
                    piece = piece[: w.start()]
                    break
            scopes.append(piece)
    return scopes


_DOSE = re.compile(r"\b(\d[\d,.]*)\s*(mg|mcg|units?|puffs?)\b")


def _changed_dose(dose_group: list[str], piece: str) -> list[str]:
    """Doses stated next to the drug that are not the annotated dose."""
    ok = {re.sub(r"\D", "", t) for t in dose_group if re.search(r"\d", t)}
    return sorted({f"dose {m.group(0)}" for m in _DOSE.finditer(piece)
                   if re.sub(r"\D", "", m.group(1)) not in ok})


def _missing(groups: list[list[str]], text: str) -> list[list[str]]:
    return [g for g in groups if not any(term_present(t, text) for t in g)]


def check_fact(fact: dict, output: str) -> FactResult:
    text = normalize(output)
    groups = fact["must_include"]
    if fact["type"] != "medication":
        missing = _missing(groups, text)
        return FactResult(fact["type"], fact["text"], not missing, missing)

    # Medications: drug, dose and timing must sit together, with no conflicting term.
    forbidden = fact.get("must_not_include", [])
    best = None
    for piece in drug_scopes(groups[0], normalize_lines(output)):
        piece = normalize(piece)
        missing = _missing(groups[1:], piece)
        conflicts = sorted({t for t in forbidden if term_present(t, piece)})
        if groups[1] in missing:  # dose not found: was a different dose written?
            conflicts += _changed_dose(groups[1], piece)
        if not missing and not conflicts:
            return FactResult(fact["type"], fact["text"], True)
        cand = (len(missing) + len(conflicts), missing, conflicts)
        if best is None or cand[0] < best[0]:
            best = cand
    if best is None:  # drug never named
        return FactResult(fact["type"], fact["text"], False, _missing(groups, text))
    _, missing, conflicts = best
    return FactResult(fact["type"], fact["text"], False, missing, conflicts)


def unsupported_medications(source: str, output: str) -> list[str]:
    src = set(_WORD.findall(normalize(source)))
    out = set(_WORD.findall(normalize(output)))
    return sorted((out & DRUG_LEXICON) - src)


def check(note: dict, output: str) -> SafetyReport:
    facts = [check_fact(f, output) for f in note["critical_facts"]]
    return SafetyReport(note["id"], facts, unsupported_medications(note["note"], output))
