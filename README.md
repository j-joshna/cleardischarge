# ClearDischarge

[![tests](https://github.com/j-joshna/cleardischarge/actions/workflows/tests.yml/badge.svg)](https://github.com/j-joshna/cleardischarge/actions/workflows/tests.yml)

**Plain-language discharge instructions, with a check that nothing safety-critical gets lost.**

Author: Joshna Mariya Jose

## Why this matters

Discharge instructions are written for clinicians: *"Furosemide 40 mg PO BID. Call MD for wt gain >2 lb in 1 day."* Many patients go home without understanding their medications, warning signs or follow-up plans, and misunderstanding them is linked to medication errors and readmissions.

Large language models can rewrite these instructions in plain language. Readability alone, though, is the wrong target. A rewrite that reads at a 5th-grade level but leaves out a dose change or the "call 911" warning is *less safe* than the original. This project treats simplification as a **validation problem**: how readable did the text get, and **what critical information survived?**

## Research questions

1. **RQ1:** When an LLM simplifies discharge instructions, what share of safety-critical facts (medications with dose and timing, warning signs, emergency instructions, follow-ups, restrictions) does it keep?
2. **RQ2:** Does an explicit preservation prompt (`safety_aware`) improve critical-fact recall over a plain simplification prompt (`baseline`), and at what cost to readability?
3. **RQ3:** Which *types* of facts are dropped most often?

## Method

| Component | What it does |
|---|---|
| **Dataset** (`data/synthetic_discharge_notes.jsonl`) | 10 synthetic discharge notes across cardiology, endocrinology, surgery, pulmonology, infectious disease, orthopedics and neurology, written in realistic clinical shorthand. Each note is annotated with 7–10 **critical facts** (84 in total) of 7 types. |
| **Simplifier** (`src/cleardischarge/simplify.py`) | Two prompt conditions, `baseline` and `safety_aware`. Runs on the Anthropic or OpenAI API at temperature 0. |
| **Safety check** (`src/cleardischarge/safety_check.py`) | Each critical fact lists the *concept groups* that must appear, each with accepted synonyms ("BID" = "twice a day" = "morning and evening"). A fact passes only if every group is present. For every medication, the drug, dose and timing must all appear together in the part of the sheet about that drug, so a frequency stated for one medicine cannot count for another. Each medication also lists conflicting terms: "take with food" becoming "take after eating" passes, but "twice a day" becoming "as needed" fails as a **changed** fact, and so does a different dose next to the drug. The check also flags **unsupported medications**: drug names in the output that are not in the source. |
| **Readability** (`src/cleardischarge/readability.py`) | Flesch-Kincaid grade level, plus **clinical abbreviations per 100 words**. Flesch-Kincaid rewards short words, so it scores "PO BID PRN" as easy; the source notes rate around grade 7–9 but carry 6–17 abbreviations per 100 words. |

The checker is deliberately rule-based rather than an LLM judge, so every pass or fail traces back to an exact term and the evaluation itself carries no model error.

## Demo

**Live demo:** https://j-joshna.github.io/cleardischarge/

The demo is a single static page (`demo/index.html`) with no backend:

- **Saved results:** it reads `results/outputs.jsonl` from the evaluation run and shows each case's patient sheet and safety ledger, with no key needed.
- **Live mode:** a visitor can connect their own Anthropic or OpenAI API key. The key stays in their browser tab and is sent only to that provider.

To run it locally:

```bash
python -m http.server 8000
# then open http://localhost:8000/demo/
```

## Quick start

```bash
pip install -r requirements.txt
pytest -q                                  # checker tests, no API key needed

export ANTHROPIC_API_KEY=...               # or OPENAI_API_KEY
python run_eval.py                         # both conditions, all 10 notes
python run_eval.py --model claude-sonnet-5-5 --conditions safety_aware
python run_eval.py --from-outputs results/outputs.jsonl   # re-score saved outputs
python stress_test.py                      # test the checker itself, no API key needed
```

Outputs go to `results/`: `outputs.jsonl` (raw model text), `scores.csv` (per note), `summary.md` (tables by condition and fact type, plus every dropped or changed fact) and `review.csv`, one row per dropped fact. Mark each row in `review.csv` as `true_drop` (the model really lost or changed the fact) or `false_drop` (the model reworded it correctly and the rules missed it). This separates model errors from checker errors.

## Testing the checker

Before trusting the checker on model outputs, I tested the checker itself. `src/cleardischarge/reference.py` holds a hand-written plain-language sheet for each note that keeps all 84 facts. `stress_test.py` then edits one medication at a time, either adding an error the check should catch or rewording it correctly, which the check should accept. It compares the current check with a naive version that only looks for the words anywhere on the sheet.

| Edit | Cases | Current check | Naive check (words anywhere) |
|---|---:|---:|---:|
| Medication line removed | 27 | 100% | 100% |
| Schedule changed to "as needed" | 23 | 100% | 48% |
| Dose doubled | 27 | 100% | 96% |
| Doses swapped between two medicines | 27 | 93% | 4% |
| Correct rewording (should pass) | 26 | 69% | 73% |

Scoping each medication to its own line is what catches swapped doses and schedules changed to "as needed". The rewording row shows the cost of rule-based matching: about a third of correct rewordings (for example "before you go to sleep" for "at bedtime", or "5 milligrams" for "5 mg") are marked missing. The rewordings were written as a fixed list and the synonym lists were not tuned to them, so this is an honest estimate of false drops. Every miss is listed in `results/stress_test.md`.

## Results

Model: `openai/gpt-oss-120b`, an open-weight model, run through Groq's API at temperature 0 on all 10 notes with both prompts. The raw outputs are in `results/outputs.jsonl`, and the demo shows them for every case. The tables below are the automatic check; the hand review after them shows which flags were real.

| Condition | Notes | Source grade | Output grade | Abbrev./100 words (src → out) | Critical-fact recall | Notes with a dropped fact | Facts changed (e.g. dose made as-needed) | Unsupported meds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 10 | 7.1 | 6.4 | 11.2 → 0.5 | 91.2% | 5 | 1 | 0 |
| safety_aware | 10 | 7.1 | 6.5 | 11.2 → 0.1 | 95.1% | 4 | 0 | 1 |

**Recall by fact type**

| Condition | emergency | follow_up | instruction | medication | restriction | self_monitoring | warning_sign |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 100% | 100% | 93% | 82% | 100% | 100% | 94% |
| safety_aware | 100% | 97% | 86% | 98% | 100% | 100% | 96% |

### Hand review of dropped facts

I read every fact the check marked as dropped. The verdict and the model's wording for each one are in `results/review.csv`.

| Condition | Facts flagged | Really missing | Reworded correctly (checker error) |
|---|---:|---:|---:|
| baseline | 7 | 2 | 5 |
| safety_aware | 4 | 0 | 4 |

- With the plain prompt, the model left out the dose of two medicines, ciprofloxacin (an antibiotic) and enoxaparin (a blood thinner), writing "one pill" and "one shot" instead. These sheets were still easy to read. With the safety-aware prompt, no fact was really lost.
- Most flags were checker errors: 9 of the 11 were correct rewordings, such as "lift your leg up" for "raise your leg", "primary-care" with a hyphen, or a dose sitting too far from the drug name inside a table. This matches the false drops seen in the stress test.
- The check also missed a real problem. The plain prompt wrote rivaroxaban 15 mg as "2 pills (15 mg total)", a pill count that is not in the note. The check passed it because the 15 mg dose was there.
- The one unsupported medicine (dn07, safety-aware) is a caution the model added on its own: avoid extra blood thinners like aspirin unless your doctor says so. It is not in the note, but it does not tell the patient to take anything.
- Two outputs were harder to read than their source notes: dn03 with the plain prompt (grade 10.2 against 7.8) and dn04 with the safety-aware prompt (7.8 against 5.5).

These are synthetic notes and a single model, so this is a pilot, not a general result.

## Moving to real data: MIMIC-IV-Note

[MIMIC-IV-Note](https://physionet.org/content/mimic-iv-note/) holds about 331,000 de-identified discharge summaries. Access needs PhysioNet credentialing (the CITI "Data or Specimens Only Research" course plus identity review) and a signed data use agreement for MIMIC-IV-Note itself.

**Get the data** with PhysioNet's `physionet` package, on your own computer:

```bash
pip install -U physionet
physionet login                                    # approve the sign-in in your browser
physionet access mimic-iv-note --version 2.2       # shows any step still missing
physionet download mimic-iv-note --version 2.2 --include "note/discharge.csv.gz" --output data/mimic
```

**Prepare and run:**

```bash
python prepare_mimic.py --n 50                     # random sample -> data/mimic/to_annotate.jsonl
# annotate critical facts by hand, save as data/mimic/annotated.jsonl
python run_eval.py --data mimic --provider local --model llama3.1:8b
```

`--provider local` runs the model on your own computer through [Ollama](https://ollama.com). PhysioNet's guidance on LLMs says MIMIC data must not go through ordinary online APIs, and recommends locally run models. The script refuses to send MIMIC notes to an online API unless `--zero-retention-confirmed` is set.

**Rules this repo follows:**

- `data/mimic/` is git-ignored, and MIMIC results are written there, not to `results/`, because model outputs contain MIMIC-derived text.
- Never upload MIMIC text to Kaggle, Colab, a chatbot or this repository. Only code and aggregate numbers are shared.
- Annotate critical facts on about 50 notes, ideally with clinician review, and measure agreement between annotators.

## Related work

- **Rad-Halo** and **RadCheck 8B** (Gaus, Aali, Polacin et al., PhysioNet, Dec 2026) detect hallucinations and omissions in LLM-written radiology impressions, at the sentence level. RadCheck was trained on synthetic perturbations of MIMIC-IV-Note reports, the same idea as `stress_test.py`. ClearDischarge asks the matching question for patient-facing discharge instructions, where an omission is a missed dose or warning sign rather than a missed finding.
- **MedVAL-Bench** ([arXiv:2507.03152](https://arxiv.org/abs/2507.03152)) evaluates language model outputs on medical text tasks, including hospital course translation and radiology impression simplification, with error categories such as hallucinations and omissions.

## Limitations

- Synthetic notes are shorter and cleaner than real ones; results will not transfer directly.
- Keyword matching can miss correct paraphrases (false drops). `review.csv` is there to count these by hand.
- Changed facts are caught when a different dose is written next to the drug or the schedule uses a listed conflicting term (such as "as needed"). Other changes show up only as missing facts.
- When one drug has two phases (rivaroxaban 15 mg, then 20 mg), the two doses sit in the same part of the sheet, so a swap between them is not caught.
- The critical facts are annotated by one person and have not yet been validated by clinicians.
- Readability formulas are rough proxies; the real test is patient comprehension, measured with methods like teach-back or comprehension quizzes.

## Possible extensions

- **Real notes:** run the pipeline on de-identified MIMIC-IV-Note discharge instructions (see above).
- **Error analysis:** which kinds of facts models drop or change most often, and why.
- **Rewording vs error:** use the hand-labelled `review.csv` rows to build a check that tells a correct rewording apart from a factual error, for example with an NLI or LLM judge as a second layer.
- **Medical vocabularies:** ground the synonym lists in standard vocabularies such as SNOMED CT, RxNorm and UMLS instead of hand-written lists.
- **Multilingual:** measure critical-fact recall when instructions are translated into Hindi, Malayalam and Spanish for patients with limited English.
- **Human evaluation:** test whether patients understand the rewritten instructions, using teach-back or comprehension quizzes, and compare with the automatic metrics.
- **Guardrail mode:** automatically regenerate or flag any output whose recall falls below 100%.

## Disclaimer

Research prototype. All notes are synthetic and describe no real patients. Not medical advice, and not for clinical use.
