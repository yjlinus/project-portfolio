"""Optional Gemini adapter. Tests pass a scripted client and never need a key."""
from http.client import HTTPSConnection
import json
import os

from engine import EditError, MAX_STEPS, TOOLS, apply_tool

SYSTEM = (
    "You control a local photo editor. Use only the registered tools. "
    "Return one function call at a time, wait for the result, and use at most four calls "
    "in total. Choose conservative settings. Ask for clarification if needed. "
    "Explain unsupported requests without calling tools. Do not invent edits. "
    "You receive text and tool results only. Do not claim to see the image."
)


def api_key():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        try:
            from google.colab import userdata
            key = (userdata.get("GEMINI_API_KEY") or "").strip()
        except Exception:
            key = ""
    if not key:
        raise EditError("Gemini needs GEMINI_API_KEY. Switch to Local for offline edits.")
    return key


def post_interaction(**params):
    """Send only the instruction, tool definitions and previous tool results."""
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key()}
    connection = HTTPSConnection("generativelanguage.googleapis.com", timeout=30)
    try:
        connection.request("POST", "/v1beta/interactions",
                           body=json.dumps(params).encode("utf-8"), headers=headers)
        response = connection.getresponse()
        if response.status != 200:
            raise EditError(f"Gemini returned HTTP {response.status}. Check the model, key and quota. "
                            "Your photo is unchanged.")
        return json.loads(response.read())
    finally:
        connection.close()


def edit_with_gemini(photo, prompt, previous_id, client=None):
    """Work on temporary images until Gemini confirms the full instruction."""
    try:
        return _run(post_interaction if client is None else client, photo, prompt, previous_id)
    except EditError:
        raise
    except TimeoutError:
        raise EditError("Gemini timed out. Your photo is unchanged. Retry or use Local.") from None
    except Exception:
        # Keep raw network errors and headers out of the editor.
        raise EditError("Gemini request failed. Check the connection, model, key and quota. "
                        "Your photo is unchanged.") from None


def output_text(steps):
    parts = []
    for step in steps:
        if step.get("type") == "model_output":
            for item in step.get("content", []):
                if item.get("type") == "text" and isinstance(item.get("text"), str):
                    parts.append(item["text"])
    return " ".join(parts).strip()


def _run(client, photo, prompt, previous_id):
    model = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.5-flash-lite"
    payload = prompt
    seen = set()
    performed = []
    while True:
        params = dict(model=model, tools=TOOLS, input=payload, system_instruction=SYSTEM)
        if previous_id:
            params["previous_interaction_id"] = previous_id
        response = client(**params)
        rid = response.get("id")
        steps = response.get("steps")
        status = response.get("status")
        if not isinstance(rid, str) or not rid or not isinstance(steps, list):
            raise EditError("Incomplete Gemini response. No changes were saved.")
        if status not in ("completed", "requires_action"):
            raise EditError("Gemini did not finish. No changes were saved.")
        calls = [s for s in steps if s.get("type") == "function_call"]
        if not calls:
            answer = output_text(steps)
            if status != "completed" or not answer:
                raise EditError("Gemini returned no confirmation. No changes were saved.")
            summary = "Applied " + ", ".join(performed) + "." if performed else "No edit applied."
            return photo, f"{summary} {answer[:500]}", rid
        if len(seen) + len(calls) > MAX_STEPS:
            raise EditError("More than four edits requested. Split the instruction. No changes were saved.")
        if len(calls) != 1:
            raise EditError("Multiple simultaneous edits received. Request one at a time.")
        step = calls[0]
        call_id = step.get("id")
        if not isinstance(call_id, str) or not call_id or call_id in seen:
            raise EditError("Missing or repeated tool call ID. No changes were saved.")
        seen.add(call_id)
        name = step.get("name")
        args = step.get("arguments")
        photo = apply_tool(photo, name, args)
        performed.append(name)
        result = {"status": "done", "operation": name, "output_size": list(photo.size)}
        payload = [{"type": "function_result", "name": name, "call_id": call_id,
                    "result": [{"type": "text", "text": json.dumps(result)}]}]
        previous_id = rid
