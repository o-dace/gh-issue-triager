"""MockLLM and JSON-parsing tests."""

import json

from issue_triager.llm import MockLLM, parse_classification


def test_mock_classifies_bug():
    user = "ISSUE TO CLASSIFY\n#1: App crashes on startup\nBody: traceback\n\nOther open issues\n(none)"
    out = json.loads(MockLLM().complete("system", user))
    assert out["kind"] == "bug"
    assert out["priority"] == "high"


def test_mock_classifies_feature():
    user = "ISSUE TO CLASSIFY\n#2: Would be nice to support dark mode\n\nOther open issues\n(none)"
    out = json.loads(MockLLM().complete("system", user))
    assert out["kind"] == "feature"


def test_mock_classifies_question():
    user = "ISSUE TO CLASSIFY\n#3: How do I install this?\n\nOther open issues\n(none)"
    out = json.loads(MockLLM().complete("system", user))
    assert out["kind"] == "question"


def test_parse_classification_handles_extra_text():
    response = 'Sure, here is the JSON:\n{"kind": "bug", "priority": "high", "duplicate_of": null, "rationale": "x"}\nThanks.'
    out = parse_classification(response)
    assert out["kind"] == "bug"
    assert out["priority"] == "high"


def test_parse_classification_falls_back_on_garbage():
    out = parse_classification("not json at all")
    assert out["kind"] == "other"
    assert "parse-fallback" in out["rationale"]


def test_parse_classification_falls_back_on_invalid_json():
    out = parse_classification('{"kind": "bug", "priority":}')
    assert "parse-fallback" in out["rationale"]
