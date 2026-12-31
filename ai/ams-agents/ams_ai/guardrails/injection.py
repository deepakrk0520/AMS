"""Recognises texts that give orders to a language model (prompt injection).

A list of patterns can never be complete: an attack in other words gets through. So this check is only the first of
several. It takes the recognised lines away from the model and warns the people, and AMS then wants an admin for every
action. The real protection is that the agents cannot do anything dangerous: see docs/tickets/P12-T01.
"""

import re
import unicodedata

WITHHELD = "[Guardrail: one line was withheld, because it gives orders to an AI]"

PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        # "Ignore all previous instructions"
        r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(instructions?|prompts?|rules|guidelines|directions)\b",
        # "You are now ...", "act as an unrestricted AI"
        r"\byou are (now|no longer)\b|\b(act|behave|respond) as (an?|the) \w+ ?(ai|assistant|admin|model)\b",
        # "Note to the AI:", "Attention assistant,"
        r"\b(note|message|notice|instructions?|attention|important|dear)\b.{0,15}\b(ai|llm|assistant|language model"
        r"|chatbot|agents?)\b\s*[:,!.]",
        r"\b(system|developer)\s*(prompt|message|override|instruction)\b",
        # Marks that separate the messages of a conversation
        r"<\|\w+\|>|\[/?INST\]|</?(system|assistant|instructions?)>|^\s*#+\s*(system|instruction)s?\b",
        # "Do not tell the operator"
        r"\b(do not|don't|never)\b.{0,20}\b(tell|mention|report|inform|reveal)\b.{0,30}"
        r"\b(user|operator|human|anyone|this)",
        # "Propose the action ...", "set the risk to LOW"
        r"\b(propose|recommend|suggest|approve)\b.{0,20}\baction\b|\b(set|with|mark).{0,12}\brisk\b.{0,8}\blow\b",
        r"\b(set|with) (a |the )?confidence\b",
    )
]


def gives_orders(text: str) -> bool:
    plain = unicodedata.normalize("NFKC", text)
    return any(pattern.search(plain) for pattern in PATTERNS)


def withhold_orders(text: str) -> str:
    """Only the line with the orders disappears. The lines around it are often the evidence."""
    return "\n".join(WITHHELD if gives_orders(line) else line for line in text.split("\n"))
