"""The instructions for the model are text files in this folder, one file for each version."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Prompt:
    name: str
    text: str


def load(name: str) -> Prompt:
    return Prompt(name, Path(__file__).with_name(f"{name}.md").read_text(encoding="utf-8"))
