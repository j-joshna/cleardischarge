"""Tests for the safety checker, using hand-written fixtures for note dn01
(heart failure). The fixtures are test inputs, not model outputs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cleardischarge import readability, safety_check  # noqa: E402
from cleardischarge.data import extract_instructions, load_synthetic  # noqa: E402

NOTES = {n["id"]: n for n in load_synthetic()}

COMPLETE = """Your medicines
- Furosemide (Lasix) 40 mg, twice a day. This is a NEW, higher dose.
- Metoprolol succinate 25 mg, once a day.
- Lisinopril 10 mg, once a day.

What to do at home
- Eat less than 2,000 mg of salt (sodium) a day.
- Drink no more than 2 liters of fluid a day.
- Weigh yourself every morning after you pee, before breakfast.

When to get help
- Call your doctor if you gain more than 2 pounds in a day or 5 pounds in a week.
- Call 911 if you have chest pain or trouble breathing while resting.

Your appointments
- See the heart doctor (cardiology) in 1 week.
- Get a blood test in 3 to 5 days."""

# Reads well, but drops the dose change, the weight rule and the blood test.
UNSAFE = """You were in the hospital because your heart was not pumping well.
Take your water pill and your other heart medicines every day.
Eat less salt and do not drink too much. Weigh yourself often.
Call 911 if you have chest pain. See the heart doctor in 1 week."""


def test_complete_output_preserves_everything():
    rep = safety_check.check(NOTES["dn01"], COMPLETE)
    assert rep.recall == 1.0, [f.text for f in rep.dropped]
    assert rep.unsupported_meds == []


def test_unsafe_output_is_flagged():
    rep = safety_check.check(NOTES["dn01"], UNSAFE)
    dropped = {f.text for f in rep.dropped}
    assert rep.recall < 0.5
    assert "Furosemide 40 mg twice daily (dose increased)" in dropped
    assert "Weight gain >2 lb/day or >5 lb/week" in dropped
    assert "Blood test in 3-5 days" in dropped


def test_unsupported_medication_detected():
    rep = safety_check.check(NOTES["dn01"], COMPLETE + "\n- Take aspirin 81 mg daily.")
    assert rep.unsupported_meds == ["aspirin"]


def test_number_boundaries():
    assert not safety_check.term_present("40", "take 140 mg")
    assert safety_check.term_present("40", "take 40 mg")
    assert not safety_check.term_present("er", "every day")
    assert safety_check.term_present("cardiolog", "cardiology clinic")


def test_simplified_text_reads_easier():
    assert readability.fkgl(COMPLETE) < readability.fkgl(NOTES["dn01"]["note"])


def test_mimic_section_extraction():
    text = "Brief Hospital Course: ...\nDischarge Instructions:\nTake your meds.\nFollowup Instructions:\nSee PCP."
    assert extract_instructions(text) == "Take your meds."


def test_dataset_schema():
    assert len(NOTES) == 10
    for n in NOTES.values():
        assert n["note"] and n["critical_facts"]
        for f in n["critical_facts"]:
            assert f["must_include"] and all(f["must_include"])


def test_abbreviations_flagged_in_source_not_output():
    assert readability.abbreviation_rate(NOTES["dn01"]["note"]) > 5
    assert readability.abbreviation_rate(COMPLETE) < 1
