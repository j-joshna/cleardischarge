# ClearDischarge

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
| **Safety check** (`src/cleardischarge/safety_check.py`) | Each critical fact lists the *concept groups* that must appear (for example drug name, dose and frequency), each with accepted synonyms ("BID" = "twice a day" = "morning and evening"). A fact passes only if every group is present. Also flags **unsupported medications**: drug names in the output that are not in the source. |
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
```

Outputs go to `results/`: `outputs.jsonl` (raw model text), `scores.csv` (per note) and `summary.md` (tables by condition and fact type, plus every dropped fact).

## Results

*Run `python run_eval.py` and paste `results/summary.md` here.*

## Moving to real data: MIMIC-IV-Note

`src/cleardischarge/data.py` includes `load_mimic_discharge()`, which reads MIMIC-IV-Note `discharge.csv` and extracts the *Discharge Instructions* section. Next steps:

1. Complete PhysioNet credentialing (CITI "Data or Specimens Only Research" training, plus the data use agreement).
2. Annotate critical facts on a sample of about 50 real notes, ideally with clinician review, and measure inter-annotator agreement.
3. Run models only in a setup that complies with the PhysioNet DUA. **Never commit MIMIC text to this repository.**

## Limitations

- Synthetic notes are shorter and cleaner than real ones; results will not transfer directly.
- Keyword matching can miss correct paraphrases (false drops) and can pass a fact that is stated wrongly, such as the right numbers attached to the wrong drug. Spot-check dropped facts by hand, and add an NLI- or LLM-based faithfulness check as a second layer.
- The critical facts are annotated by one person and have not yet been validated by clinicians.
- Readability formulas are rough proxies; the real test is patient comprehension, measured with methods like teach-back or comprehension quizzes.

## Possible extensions

- **Faithfulness beyond recall:** detect *changed* facts (wrong dose or frequency), not only missing ones.
- **Multilingual:** measure critical-fact recall when instructions are translated into Hindi, Malayalam and Spanish for patients with limited English.
- **Human evaluation:** comprehension testing with lay readers, compared against the automatic metrics.
- **Guardrail mode:** automatically regenerate or flag any output whose recall falls below 100%.

## Disclaimer

Research prototype. All notes are synthetic and describe no real patients. Not medical advice, and not for clinical use.
