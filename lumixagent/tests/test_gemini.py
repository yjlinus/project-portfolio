"""Simulate Gemini Interactions replies, including failures after a valid edit."""
import json
from unittest.mock import Mock

import pytest

from editor import Editor


def step(name="rotate_photo", args=None, ident="c1"):
    if args is None:
        args = {"degrees": 90}
    return dict(type="function_call", id=ident, name=name, arguments=args)


def reply(*steps, ident="r1", text="", status="completed"):
    output = list(steps)
    if text:
        output.append({"type": "model_output", "content": [{"type": "text", "text": text}]})
    return dict(id=ident, steps=output, status=status)


def scripted(*steps):
    return Mock(side_effect=steps)


def test_two_calls_one_commit_and_context(session, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    client = scripted(reply(step(), status="requires_action"),
                      reply(step("add_border", {"size": 6, "color": "white"}, "c2"), ident="r2"),
                      reply(ident="r3", text="Done."),
                      reply(ident="r4", text="Which direction?"))
    changed, message = session.apply("rotate and add a border", use_gemini=True, client=client)
    assert changed.current.size == (332, 492) and "Done" in message
    assert len(changed.history) == 1 and changed.previous_id == "r3"
    assert changed.undo()[0].previous_id is None and changed.reset()[0].previous_id is None
    assert changed.load(session.current)[0].previous_id is None
    clarified, message = changed.apply("another flip", use_gemini=True, client=client)
    assert "Which direction?" in message and clarified.previous_id == "r4"
    assert len(clarified.history) == 1 and changed.export() == clarified.export()
    calls = client.call_args_list
    assert calls[0].kwargs["model"] == "test-model"
    assert calls[0].kwargs["input"] == "rotate and add a border"
    assert "previous_interaction_id" not in calls[0].kwargs
    assert [c.kwargs["previous_interaction_id"] for c in calls[1:]] == ["r1", "r2", "r3"]
    result = calls[1].kwargs["input"][0]
    assert result["call_id"] == "c1" and result["name"] == "rotate_photo"
    assert json.loads(result["result"][0]["text"])["output_size"] == [320, 480]
    assert "base64" not in json.dumps([c.kwargs for c in calls])
    assert changed.apply("square")[0].previous_id is None


@pytest.mark.parametrize("failure, expected", [
    (TimeoutError("secret-value"), "timed out"),
    (ConnectionError("secret-value"), "failed"),
    (RuntimeError("secret-value quota exceeded"), "failed"),
    (reply(step("unknown", {}, "c2")), "unknown"),
    (reply(step("crop_to_square", [], "c2")), "arguments"),
    (reply(step("adjust_brightness", {"factor": -2}, "c2")), "between"),
    (reply(step("flip_photo", {"direction": "bad"}, "c2")), "direction"),
    (reply(step("rotate_photo", {"degrees": 33}, "c2")), "degrees"),
    (reply(step(ident="c1")), "repeated"),
    (reply(step(ident="")), "missing"),
    (reply(ident=""), "incomplete"),
    (reply(step(ident="c2"), step(ident="c3")), "simultaneous"),
    (reply(text=""), "confirmation"),
    (reply(text="not allowed", status="failed"), "finish"),
    (dict(id="broken"), "incomplete"),
])
def test_failure_after_one_valid_step_rolls_back(session, failure, expected):
    earlier = session.apply("square")[0]
    state = Editor(earlier.original, earlier.current, earlier.history, (), "known-good")
    before = state.export()
    client = scripted(reply(step()), failure)
    result, msg = state.apply("do a series of edits", use_gemini=True, client=client)
    assert result is state and result.export() == before and result.previous_id == "known-good"
    assert expected in msg.lower() and "secret-value" not in msg
    assert client.call_count == 2


def test_fifth_tool_rolls_back_entire_instruction(session):
    chain = [reply(step("add_border", {"size": 2, "color": "black"}, f"c{i}"),
                   ident=f"r{i}") for i in range(5)]
    client = scripted(*chain)
    result, msg = session.apply("many borders", use_gemini=True, client=client)
    assert result is session and "four" in msg
    assert client.call_count == 5


def test_four_tools_are_allowed(session):
    chain = [reply(step("add_border", {"size": 2, "color": "black"}, f"c{i}"),
                   ident=f"r{i}") for i in range(4)]
    client = scripted(*chain, reply(text="OK", ident="finish"))
    result, _ = session.apply("four borders", use_gemini=True, client=client)
    assert result.current.size == (496, 336) and len(result.history) == 1


def test_no_key_error_does_not_break_offline_editor(session, monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "google.colab", None)
    state, msg = session.apply("please brighten", use_gemini=True)
    assert "GEMINI_API_KEY" in msg and state is session
    assert state.apply("square")[0].current.size == (320, 320)


def test_local_blank_and_no_upload_never_call_service(session):
    client = scripted()
    session.apply("rotate", use_gemini=False, client=client)
    session.apply("  ", use_gemini=True, client=client)
    Editor().apply("rotate", use_gemini=True, client=client)
    client.assert_not_called()


def mock_connection(monkeypatch, *results):
    monkeypatch.setenv("GEMINI_API_KEY", "test-credential")
    factory = Mock()
    factory.return_value.getresponse.side_effect = results
    monkeypatch.setattr("gemini_client.HTTPSConnection", factory)
    return factory


def test_http_request_and_followup(session, monkeypatch):
    first = Mock(status=200)
    first.read.return_value = json.dumps(reply(step(), status="requires_action")).encode()
    last = Mock(status=200)
    last.read.return_value = json.dumps(reply(text="Rotated.", ident="r2")).encode()
    factory = mock_connection(monkeypatch, first, last)
    changed, message = session.apply("rotate clockwise", use_gemini=True)
    assert changed.current.size == (320, 480) and "Rotated." in message
    assert changed.previous_id == "r2"
    factory.assert_called_with("generativelanguage.googleapis.com", timeout=30)
    calls = factory.return_value.request.call_args_list
    assert len(calls) == 2 and factory.return_value.close.call_count == 2
    for call in calls:
        assert call.args == ("POST", "/v1beta/interactions")
        assert call.kwargs["headers"]["x-goog-api-key"] == "test-credential"
        assert b"test-credential" not in call.kwargs["body"]
        assert b"base64" not in call.kwargs["body"]
    body = json.loads(calls[0].kwargs["body"])
    assert body["input"] == "rotate clockwise" and len(body["tools"]) == 14
    followup = json.loads(calls[1].kwargs["body"])
    assert followup["previous_interaction_id"] == "r1"
    assert followup["input"][0]["call_id"] == "c1"


@pytest.mark.parametrize("status", [302, 400, 401, 403, 429, 503])
def test_http_failure_preserves_state_and_does_not_follow_redirects(session, monkeypatch, status):
    response = Mock(status=status)
    factory = mock_connection(monkeypatch, response)
    result, message = session.apply("rotate", use_gemini=True)
    assert result is session and str(status) in message and "test-credential" not in message
    factory.return_value.request.assert_called_once()
    factory.return_value.close.assert_called_once()
    response.read.assert_not_called()


def test_unreadable_response_is_discarded(session, monkeypatch):
    response = Mock(status=200)
    response.read.return_value = b"invalid JSON"
    factory = mock_connection(monkeypatch, response)
    result, message = session.apply("crop", use_gemini=True)
    assert result is session and "failed" in message and "test-credential" not in message
    factory.return_value.close.assert_called_once()
