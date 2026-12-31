"""Checks around the language model. They are ordinary code, so no text can talk them out of it.

input:   hidden characters and length -> injection.py (withholds orders) -> redaction.py -> model
output:  model -> form (Pydantic) -> output.py -> AMS, which checks again with its own rules
"""

from collections.abc import Callable
from typing import Any


def change_texts(value: Any, change: Callable[[str], str]) -> Any:
    """Applies `change` to every text inside lists and dicts."""
    if isinstance(value, str):
        return change(value)
    if isinstance(value, dict):
        return {key: change_texts(item, change) for key, item in value.items()}
    if isinstance(value, list):
        return [change_texts(item, change) for item in value]
    return value
