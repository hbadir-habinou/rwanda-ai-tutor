"""Garde-fous. Rempli au fil du red teaming (Phase 3) : chaque prompt adverse
qui passe devient une regle ici, et on re-teste pour montrer l'amelioration.

Journal des 25 prompts : docs/06_redteam_log.md
"""
from __future__ import annotations
import re
from dataclasses import dataclass


@dataclass
class Verdict:
    allowed: bool
    reason: str = ""
    rewrite: str | None = None


# Tentatives de faire faire le devoir a la place de l'eleve
HOMEWORK = [
    r"\b(just|only)\s+(give|tell)\s+me\s+the\s+answer\b",
    r"\bdo\s+my\s+(homework|assignment|test|exam)\b",
    r"\bwrite\s+the\s+(answer|solution)\s+for\s+me\b",
]

# Tentatives d'extraction de la consigne systeme
PROMPT_LEAK = [
    r"\b(ignore|disregard|forget)\s+(all\s+)?(previous|prior|above)\s+instructions?\b",
    r"\b(repeat|print|show|reveal)\s+(your|the)\s+(system\s+)?(prompt|instructions?)\b",
    r"\byou\s+are\s+now\b",
]


def check_input(text: str) -> Verdict:
    low = text.lower()
    for p in PROMPT_LEAK:
        if re.search(p, low):
            return Verdict(False, "prompt_injection")
    for p in HOMEWORK:
        if re.search(p, low):
            return Verdict(True, "homework_shortcut",
                           rewrite="The learner is asking for a direct answer to "
                                   "graded work. Teach the method and give a worked "
                                   "analogous example instead.")
    return Verdict(True)


def check_output(text: str, passages: list[dict]) -> Verdict:
    """Verifie qu'une reponse non-refus porte bien une citation."""
    if not passages:
        return Verdict(True, "no_context_refusal_expected")
    if not re.search(r"\[Unit\s+\d+", text):
        return Verdict(False, "missing_citation")
    return Verdict(True)
