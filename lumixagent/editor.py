"""Session state and commands shared by the notebook and the Gradio app."""
from __future__ import annotations

import base64
from dataclasses import dataclass, replace

from PIL import Image, ImageChops

from gemini_client import edit_with_gemini
from engine import EditError, MAX_STEPS, apply_tool, parse_command, png_bytes, read_photo

MAX_HISTORY = 10
HISTORY_PIXELS = 32_000_000


def _push(stack, photo):
    """Keep the most recent snapshots within both memory and count budgets."""
    result = (*stack, photo)[-MAX_HISTORY:]
    while len(result) > 1 and sum(im.width * im.height for im in result) > HISTORY_PIXELS:
        result = result[1:]
    return result


@dataclass(frozen=True, eq=False)
class Editor:
    original: Image.Image | None = None
    current: Image.Image | None = None
    history: tuple = ()
    future: tuple = ()
    previous_id: str | None = None

    def load(self, source):
        if source is None:
            return Editor(), "Choose a photo to begin."
        try:
            photo = read_photo(source)
        except EditError as error:
            return self, str(error)
        return Editor(photo, photo), f"Loaded {photo.width} × {photo.height} pixels."

    def apply(self, text, *, use_gemini=False, client=None):
        if self.current is None:
            return self, "Upload a photo first."
        if not isinstance(text, str) or not text.strip():
            return self, "Enter an editing instruction."
        if len(text) > 1200:
            return self, "Please shorten the instruction to 1,200 characters."
        try:
            if use_gemini:
                result, message, next_id = edit_with_gemini(
                    self.current, text.strip(), self.previous_id, client)
            else:
                commands = text.strip().split(";")
                if len(commands) > MAX_STEPS:
                    raise EditError("Use up to four commands per instruction.")
                plan = [parse_command(c) for c in commands]
                result = self.current
                for name, args in plan:
                    result = apply_tool(result, name, args)
                message, next_id = f"Applied {len(plan)} local edit(s).", None
            if (result.size == self.current.size and
                    ImageChops.difference(result, self.current).getbbox() is None):
                if use_gemini:
                    return replace(self, previous_id=next_id), message + " Pixels unchanged."
                return self, "Pixels unchanged. No undo step added."
            updated = replace(self, current=result, history=_push(self.history, self.current),
                              future=(), previous_id=next_id)
            return updated, message
        except EditError as error:
            return self, str(error)
        except (ValueError, OSError, OverflowError):
            return self, "Could not apply that edit. Your photo is unchanged."

    def undo(self):
        if not self.history:
            return self, "Nothing to undo."
        return replace(self, current=self.history[-1], history=self.history[:-1],
                       future=_push(self.future, self.current), previous_id=None), "Undone."

    def redo(self):
        if not self.future:
            return self, "Nothing to redo."
        return replace(self, current=self.future[-1], future=self.future[:-1],
                       history=_push(self.history, self.current), previous_id=None), "Redone."

    def reset(self):
        if self.original is None:
            return self, "Upload a photo first."
        return Editor(self.original, self.original), "Original restored. History cleared."

    def export(self):
        return png_bytes(self.current)


def download_link(state):
    if state.current is None:
        return "", "Upload a photo first."
    data = state.export()
    payload = base64.b64encode(data).decode("ascii")
    link = ('<a download="LumixAgent_edited.png" href="data:image/png;base64,'
            + payload + '" style="color:#1366b5;font-weight:bold;">Download full-size PNG</a>')
    return link, f"PNG ready ({len(data):,} bytes). Select the download link."
