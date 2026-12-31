from repolens.llm.node import classify_intent


class MisclassifyingLLM:
    enabled = True

    def json_call(self, *_args, **_kwargs):
        return {"intent": "OFF_TOPIC"}


def test_find_library_query_is_not_refused_when_llm_says_off_topic():
    query = "find me a python library for async http with retries"

    assert classify_intent(MisclassifyingLLM(), query) == "REPO_SEARCH"
