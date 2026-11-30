import re

_PATTERNS = {
    "email": r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    "rrn": r"(?<!\d)\d{6}-?[1-8]\d{6}(?!\d)",
    "phone": (
        r"(?<!\w)(?:\+82[-.\s]?|0)(?:1[016789]|2|[3-6][1-5]|70)"
        r"[-.\s]?\d{3,4}[-.\s]?\d{4}(?!\d)"
    ),
    "api_key": r"(?<![\w-])(?:sk-(?:proj-)?|ghp_|AIza)[A-Za-z0-9_-]{8,}",
}

MAX_BYTES = 5 * 1024 * 1024


def mask_pii(text: str) -> tuple[str, list[str]]:
    detected = []
    for kind, pattern in _PATTERNS.items():
        text, count = re.subn(pattern, f"[{kind.upper()}]", text)
        if count:
            detected.append(kind)
    return text, detected


def validate_payload_size(size_bytes: int, max_bytes: int = MAX_BYTES) -> None:
    if not 0 <= size_bytes <= max_bytes:
        raise ValueError("입력 크기 한도를 초과했습니다.")
