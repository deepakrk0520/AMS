"""Personal data and secrets do not leave our systems. Whatever goes to OpenAI passes `redact`."""

import re
from collections.abc import Callable
from ipaddress import ip_address

from prometheus_client import Counter

REDACTED = Counter("ams_ai_redactions_total", "Personal data and secrets that were removed", ["kind"])

SECRET_NAMES = r"password|passwd|pwd|secret|client_secret|api[_-]?key|access[_-]?key|token|session[_-]?id|cookie"
PERSONAL_NAMES = (
    r"first[_-]?name|last[_-]?name|full[_-]?name|customer[_-]?name|phone(?:[_-]?number)?|street|postal[_-]?code"
    r"|(?:shipping|billing|delivery)[_-]?address|date[_-]?of[_-]?birth"
)


# The start of a word. In JSON, a line break is written as "\n", and that n does not belong to the word behind it.
START = r"(?:(?<=\\[nrt])|(?<!\\)\b)"
API_KEYS = r"sk-|[sr]k_(?:live|test)_|gh[pousr]_|github_pat_|xox[abpr]-|whsec_|AKIA"


def field(names: str) -> str:
    """`name=value`, `name: value` and `"name": "value"`, also inside of JSON that is itself a text in JSON."""
    name = rf'(?:\w{{1,40}}[_-])?(?:{names})\\*["\']?\s*[=:]\s*'
    value = r'\\*"[^"\\]*\\*"|\'[^\']*\'|[^\s"\'\\,;&})\]]+'
    return rf"(?i:{START}({name})(?:{value}))"


def is_card(match: re.Match) -> bool:
    """The last digit of a card number is a checksum (Luhn), so most other numbers are recognised as harmless."""
    digits = [int(char) for char in match[0] if char.isdigit()]
    doubled = [sum(divmod(digit * 2, 10)) for digit in digits[-2::-2]]
    return (sum(digits[-1::-2]) + sum(doubled)) % 10 == 0


def is_public(match: re.Match) -> bool:
    """Addresses of our containers are private, and useful for the diagnosis. A public one can belong to a customer."""
    try:
        return ip_address(match[0]).is_global
    except ValueError:
        return False


def always(match: re.Match) -> bool:
    return True


# The logs contain texts of strangers, so the patterns must be fast for every text: repetitions have a limit.
# The order matters: a secret can contain something that looks like an email address.
RULES: list[tuple[str, re.Pattern, Callable[[re.Match], bool]]] = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*KEY-----|\Z)", re.S), always),
    ("token", re.compile(START + r"eyJ[\w-]+\.[\w-]+\.[\w-]*"), always),
    ("token", re.compile(START + r"(?i:(?:bearer|basic)\s+)(?=[\w+/.~-]*\d)[\w+/.~-]{12,}=*"), always),
    ("api key", re.compile(rf"{START}(?:{API_KEYS})[\w/+=-]{{12,}}"), always),
    ("password", re.compile(r"(?<=://)[^\s:/@]*:[^\s/@]+(?=@)"), always),
    ("secret", re.compile(field(SECRET_NAMES)), always),
    ("personal data", re.compile(field(PERSONAL_NAMES)), always),
    ("email", re.compile(START + r"[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63})+"), always),
    ("card number", re.compile(START + r"[3-6]\d{3}(?:[ -]?\d){9,12}\b"), is_card),
    ("iban", re.compile(START + r"[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"), always),
    ("phone number", re.compile(r"(?<![\w.])\+\d{1,3}(?:[ ()/-]{0,2}\d){7,12}\b"), always),
    ("ip address", re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])"), is_public),
]  # fmt: skip


def redact(text: str) -> str:
    """Replaces each find with its kind, so the model still knows that there was something."""
    for kind, pattern, applies in RULES:

        def replace(match: re.Match, kind=kind, applies=applies) -> str:
            if not applies(match):
                return match[0]
            REDACTED.labels(kind).inc()
            name = match[1] if kind in ("secret", "personal data") else ""
            return f"{name}[{kind}]"

        text = pattern.sub(replace, text)
    return text
