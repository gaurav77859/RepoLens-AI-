import httpx

from repolens.config import Settings
from repolens.llm.node import extract_requirements
from repolens.models import Requirements
from repolens.retrieval.embeddings import Embedder
from repolens.retrieval.pipeline import retrieve
from repolens.retrieval.query_gen import generate_queries
from repolens.retrieval.rerank import Reranker


class DisabledLLM:
    enabled = False


def test_fallback_requirements_create_clean_python_queries():
    query = "find me a python library for async http with retries"

    requirements = extract_requirements(DisabledLLM(), query)
    queries = generate_queries(requirements)

    assert requirements.goal == "async http retries"
    assert requirements.languages == ["Python"]
    assert queries[0] == "async http retries language:python is:public fork:false"
    assert "find me" not in " ".join(queries)


def test_gemini_uses_compatible_endpoint_with_default_openai_url():
    settings = Settings(
        GEMINI_API_KEY="test-key",
        llm_model="gemini-3.5-flash-lite",
        openai_base_url="https://api.openai.com/v1",
    )

    assert settings.llm_base_url == (
        "https://generativelanguage.googleapis.com/v1beta/openai/"
    )


def test_retrieval_reports_github_http_errors():
    class FailingClient:
        def get(self, *_args, **_kwargs):
            request = httpx.Request("GET", "https://api.github.com/search/repositories")
            return httpx.Response(503, request=request)

    result = retrieve(
        FailingClient(),
        Requirements(goal="async http retries", languages=["Python"]),
        embedder=Embedder(backend="none"),
        reranker=Reranker(enabled=False),
    )

    assert not result.candidates
    assert result.errors
    assert "503" in result.errors[0]
