import unicodedata


def without_hidden_characters(text: str) -> str:
    """Removes characters that nobody can see, but that a language model reads.

    The Unicode category C contains control characters, zero-width characters and marks that change the direction
    of writing.
    """
    return "".join(char for char in text if char in "\n\t" or unicodedata.category(char)[0] != "C")
