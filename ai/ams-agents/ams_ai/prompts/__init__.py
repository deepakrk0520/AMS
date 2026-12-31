"""The instructions for the agents are text files in this folder, one file for each version."""

from pathlib import Path


def load(name: str) -> str:
    return Path(__file__).with_name(f"{name}.md").read_text(encoding="utf-8")
