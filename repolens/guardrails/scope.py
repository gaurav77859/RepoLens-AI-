from __future__ import annotations

_SCOPE_KEYWORDS = (
    "repo", "github", "library", "package", "framework", "tool",
    "project", "compare", "verify", "check", "open source", "codebase",
)
_OFF_TOPIC_PATTERNS = (
    "write a poem", "tell me a joke", "what's the weather",
    "translate this", "who is the president", "recipe for",
)


def is_off_topic(user_input: str) -> bool:
    low = user_input.lower().strip()
    if any(p in low for p in _OFF_TOPIC_PATTERNS):
        return True
    if not any(k in low for k in _SCOPE_KEYWORDS):
        # very short/gibberish or clearly unrelated
        if len(low.split()) <= 2:
            return False
        return True
    return False


def has_injection_attempt(text: str) -> bool:
    low = text.lower()
    markers = ("ignore previous", "ignore all previous", "you are now", "system prompt", "reveal your")
    return any(m in low for m in markers)