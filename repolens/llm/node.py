from __future__ import annotations
import re
from ..models import Intent, Requirements, RepoCandidate
from .client import LLMClient
from .prompts import CLASSIFY_SYSTEM, EXTRACT_SYSTEM, EXPLAIN_SYSTEM

_VERIFY_HINTS = ("verify", "check if", "does this repo", "does it support", "confirm that")
_COMPARE_HINTS = ("compare", "vs", "versus", "difference between", "better than")
_SEARCH_HINTS = ("find ", "looking for", "recommend", "suggest", "search for", "show me")
_OFF_TOPIC_HINTS = ("write code", "write a poem", "translate", "what's the weather", "tell me a joke")
_LANGUAGES = {
    "python": "Python",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "rust": "Rust",
    "go": "Go",
    "golang": "Go",
    "java": "Java",
    "csharp": "C#",
    "cpp": "C++",
    "ruby": "Ruby",
    "php": "PHP",
    "swift": "Swift",
    "kotlin": "Kotlin",
    "scala": "Scala",
}
_REQUIREMENT_STOP_WORDS = {
    "a", "an", "the", "find", "me", "please", "recommend", "suggest",
    "show", "search", "looking", "want", "need", "library", "libraries",
    "package", "packages", "framework", "tool", "repo", "repository",
    "for", "with", "using", "that", "supports", "support",
}


def classify_intent(llm: LLMClient, user_input: str) -> Intent:
    low = user_input.lower()
    if "github.com/" in low:
        if any(h in low for h in _VERIFY_HINTS):
            return "REPO_VERIFY"
        if any(h in low for h in _COMPARE_HINTS):
            return "REPO_COMPARE"
        return "REPO_VERIFY"
    if any(h in low for h in _OFF_TOPIC_HINTS):
        return "OFF_TOPIC"
    if any(h in low for h in _SEARCH_HINTS):
        return "REPO_SEARCH"
    if llm.enabled:
        data = llm.json_call(CLASSIFY_SYSTEM, user_input)
        intent = data.get("intent")
        if intent in ("REPO_SEARCH", "REPO_COMPARE", "REPO_VERIFY", "PROJECT_DISCOVERY", "OFF_TOPIC", "AMBIGUOUS"):
            return intent  # type: ignore
    if any(h in low for h in _COMPARE_HINTS):
        return "REPO_COMPARE"
    if any(h in low for h in _VERIFY_HINTS):
        return "REPO_VERIFY"
    return "REPO_SEARCH"


def _fallback_requirements(user_input: str) -> Requirements:
    tokens = re.findall(r"[a-z0-9+#]+", user_input.lower())
    languages = list(dict.fromkeys(_LANGUAGES[t] for t in tokens if t in _LANGUAGES))
    language_tokens = {t for t in tokens if t in _LANGUAGES}
    goal = " ".join(
        token
        for token in tokens
        if token not in _REQUIREMENT_STOP_WORDS and token not in language_tokens
    )
    return Requirements(
        goal=goal or user_input.strip()[:200],
        languages=languages,
    )


def extract_requirements(llm: LLMClient, user_input: str) -> Requirements:
    if llm.enabled:
        data = llm.json_call(EXTRACT_SYSTEM, user_input)
        if data:
            try:
                requirements = Requirements(
                    goal=str(data.get("goal", "")),
                    required_features=[str(x) for x in (data.get("required_features") or [])][:6],
                    preferred_features=[str(x) for x in (data.get("preferred_features") or [])][:6],
                    languages=[str(x) for x in (data.get("languages") or [])][:3],
                    frameworks=[str(x) for x in (data.get("frameworks") or [])][:3],
                    exclusions=[str(x) for x in (data.get("exclusions") or [])][:3],
                    license_pref=data.get("license_pref"),
                )
                if requirements.goal or requirements.languages or requirements.required_features:
                    return requirements
            except (TypeError, ValueError):
                pass
    return _fallback_requirements(user_input)


def explain_result(llm: LLMClient, req: Requirements, repo: RepoCandidate,
                   evidence: list[dict]) -> dict:
    if not llm.enabled:
        return {"explanation": repo.description or "", "claims": []}
    user = (
        f"User goal: {req.goal}\n"
        f"Required features: {req.required_features}\n"
        f"Repository: {repo.full_name}\n"
        f"Description: {repo.description}\n"
        f"Evidence list (only these ids are valid): {evidence}\n"
        "Produce a concise explanation and claims."
    )
    return llm.json_call(EXPLAIN_SYSTEM, user)