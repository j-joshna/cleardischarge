"""Readability metrics. Uses textstat when installed, with a built-in
Flesch-Kincaid fallback so the pipeline runs with no extra dependencies."""

from __future__ import annotations

import re

try:
    import textstat  # type: ignore
except ImportError:  # pragma: no cover
    textstat = None

# Clinical shorthand a patient is unlikely to know. Flesch-Kincaid rewards short
# words, so it rates "Furosemide 40 mg PO BID" as easy; this metric catches that.
ABBREVIATIONS = {
    "bid", "tid", "qid", "qhs", "qam", "prn", "po", "sc", "sq", "im", "iv", "npo", "sob",
    "doe", "cp", "le", "wt", "bg", "pt", "pts", "pod", "s/p", "dx", "hx", "tx", "rx", "abx",
    "md", "pcp", "ed", "er", "ra", "ac", "hs", "wk", "wks", "mdi", "wbat", "cxr", "bmp",
    "cr", "k+", "na", "af", "rvr", "tia", "dvt", "pe", "copd", "aecopd", "adhf", "cap",
    "rll", "tka", "us", "nsaids", "nsaid", "outpt", "q4h", "q6h", "q8h", "q4-6h", "x",
}
_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9/+\-]*")


def abbreviation_rate(text: str) -> float:
    """Clinical abbreviations per 100 words."""
    toks = _TOKEN.findall(text)
    if not toks:
        return 0.0
    hits = sum(t.lower().strip("-") in ABBREVIATIONS and (t.isupper() or t.lower() in {"x", "s/p"})
               for t in toks)
    return 100 * hits / len(toks)


def _syllables(word: str) -> int:
    word = word.lower()
    groups = re.findall(r"[aeiouy]+", word)
    n = len(groups)
    if word.endswith("e") and n > 1 and not word.endswith(("le", "ee")):
        n -= 1
    return max(n, 1)


def fkgl(text: str) -> float:
    """Flesch-Kincaid grade level (US school grade needed to read the text)."""
    global textstat
    if textstat is not None:
        try:
            return float(textstat.flesch_kincaid_grade(text))
        except Exception:  # e.g. dictionary download blocked offline
            textstat = None
    sentences = max(len(re.findall(r"[.!?]+(?:\s|$)", text)), 1)
    words = re.findall(r"[A-Za-z]+", text)
    if not words:
        return 0.0
    syl = sum(_syllables(w) for w in words)
    return 0.39 * len(words) / sentences + 11.8 * syl / len(words) - 15.59


def summary(text: str) -> dict[str, float]:
    out = {"fkgl": round(fkgl(text), 1), "abbrev_per_100w": round(abbreviation_rate(text), 1),
           "words": len(re.findall(r"\S+", text))}
    if textstat is not None:
        try:
            out["flesch_reading_ease"] = round(float(textstat.flesch_reading_ease(text)), 1)
        except Exception:
            pass
    return out
