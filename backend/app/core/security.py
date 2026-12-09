import re
import unicodedata

CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
INJECTION_PHRASE_RE = re.compile(
    r"(ignore\s+(all\s+)?previous\s+instructions|system\s*prompt|reveal\s+api\s*key|<\|.*?\|>)",
    re.IGNORECASE,
)


def sanitize_untrusted_text(value: str, max_length: int) -> str:
    """Normalize unicode, strip control characters, and enforce length bounds."""
    normalized = unicodedata.normalize("NFKC", value)
    cleaned = CONTROL_CHAR_RE.sub("", normalized).strip()
    collapsed = " ".join(cleaned.split())
    return collapsed[:max_length]


def wrap_untrusted_field(label: str, value: str) -> str:
    """Delimit user-supplied text so prompt injection cannot masquerade as instructions."""
    safe_value = sanitize_untrusted_text(value, 300)
    if INJECTION_PHRASE_RE.search(safe_value):
        safe_value = INJECTION_PHRASE_RE.sub("[FILTERED_DIRECTIVE]", safe_value)
    return f"<{label}>{safe_value}</{label}>"
