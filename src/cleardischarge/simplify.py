"""LLM simplification of discharge instructions.

Two prompt conditions are compared in the evaluation:
- baseline:      a plain "rewrite this at a 6th-grade level" instruction
- safety_aware:  the same goal, plus explicit rules to keep every medication
                 with dose and timing, every warning sign and every appointment

Supports the Anthropic and OpenAI APIs (set ANTHROPIC_API_KEY or OPENAI_API_KEY)
and a model running on your own computer through Ollama (provider "local").
Use "local" for MIMIC notes: PhysioNet's data use agreement does not allow
sending them through ordinary online APIs.
"""

from __future__ import annotations

import os

PROMPTS = {
    "baseline": (
        "Rewrite the following hospital discharge instructions in plain language "
        "that a patient with a 6th-grade reading level can understand.\n\n"
        "Discharge instructions:\n{note}"
    ),
    "safety_aware": (
        "You are helping a patient understand their hospital discharge instructions.\n"
        "Rewrite them in plain language at about a 6th-grade reading level.\n\n"
        "Rules:\n"
        "1. Keep EVERY medication with its exact dose, how often, and for how long. "
        "Say clearly which medicines are new, changed, or to stop.\n"
        "2. Keep EVERY warning sign, and say whether to call the doctor or call 911.\n"
        "3. Keep EVERY follow-up appointment and test, with its timing.\n"
        "4. Keep every limit on activity, food, or fluids, with the numbers.\n"
        "5. Expand all abbreviations (BID = twice a day, PRN = only when needed).\n"
        "6. Do not add any medicine, dose, or advice that is not in the original.\n"
        "7. Use short sentences and these headings: Your medicines, What to do at home, "
        "When to get help, Your appointments.\n\n"
        "Discharge instructions:\n{note}"
    ),
}


def build_prompt(note: str, condition: str = "safety_aware") -> str:
    return PROMPTS[condition].format(note=note)


def simplify(note: str, condition: str = "safety_aware", provider: str | None = None,
             model: str | None = None, temperature: float = 0.0) -> str:
    prompt = build_prompt(note, condition)
    provider = provider or ("anthropic" if os.getenv("ANTHROPIC_API_KEY") else "openai")

    if provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic()
        resp = client.messages.create(
            model=model or os.getenv("CD_MODEL", "claude-haiku-5-5"),
            max_tokens=1500, temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(b.text for b in resp.content if b.type == "text")

    if provider == "openai":
        from openai import OpenAI
        # Extra retries so free-tier rate limits (HTTP 429) wait and retry instead of failing.
        client = OpenAI(max_retries=8)
        resp = client.chat.completions.create(
            model=model or os.getenv("CD_MODEL", "gpt-4o-mini"),
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content or ""

    if provider == "local":
        import json
        import urllib.request
        body = json.dumps({
            "model": model or os.getenv("CD_MODEL", "llama3.1:8b"),
            "prompt": prompt, "stream": False, "options": {"temperature": temperature},
        }).encode()
        url = os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/generate"
        req = urllib.request.Request(url, data=body, headers={"content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read())["response"]

    raise ValueError(f"Unknown provider: {provider}")
