"""Text from outside: alerts, people, and the AI."""

import unicodedata
from typing import Annotated

from pydantic import AfterValidator


def without_hidden_characters(text: str) -> str:
    """Removes characters that nobody can see, but that a program or a language model reads.

    They can hide instructions for the AI, or make a line look different from what it says. The Unicode category C
    contains control characters, zero-width characters and marks that change the direction of writing.
    """
    return "".join(char for char in text if char in "\n\t" or unicodedata.category(char)[0] != "C")


Visible = AfterValidator(without_hidden_characters)
VisibleText = Annotated[str, Visible]
