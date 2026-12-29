"""Interactive notebook editor. Uses a kernel, with no second web server."""
from html import escape
from pathlib import Path
from uuid import uuid4

import ipywidgets as w
from PIL import Image, ImageDraw

from editor import Editor, download_link
from engine import png_bytes


def sample_photo():
    """The original notebook's small offline test scene."""
    photo = Image.new("RGB", (640, 420), "#7fb4d8")
    draw = ImageDraw.Draw(photo)
    draw.ellipse((180, 60, 430, 310), fill="#f3ce59", outline="#243447", width=8)
    draw.rectangle((0, 330, 640, 420), fill="#4c8b5b")
    return photo


def preview(photo):
    if photo is None:
        return b""
    view = photo.copy()
    view.thumbnail((640, 400), Image.Resampling.LANCZOS)
    return png_bytes(view)


def preview_widget():
    # Keep portrait and landscape images proportional inside equal-height panels.
    layout = w.Layout(width="100%", height="330px", max_width="100%",
                      object_fit="contain", object_position="center center")
    return w.Image(format="png", layout=layout)


def button(name, icon="", style=""):
    return w.Button(description=name, icon=icon, button_style=style, layout=w.Layout(width="auto"))


def row(*items):
    return w.HBox(list(items), layout=w.Layout(flex_flow="row wrap", align_items="center"))


class NotebookEditor:
    def __init__(self):
        self.state = Editor()
        self.upload = w.FileUpload(accept=".jpg,.jpeg,.png,.webp", multiple=False, description="Open photo")
        self.example = button("Try sample", "picture-o")
        self.clear = button("Clear", "times")
        self.mode = w.ToggleButtons(options=["Local", "Gemini"], value="Local")
        self.text = w.Text(placeholder="Try square; vivid; border 8 white",
                           layout=w.Layout(width="100%"))
        self.apply = button("Apply", "check", "primary")
        self.undo = button("Undo", "undo")
        self.redo = button("Redo", "repeat")
        self.reset = button("Reset", "refresh")
        self.prepare = button("Prepare PNG", "download", "success")
        self.status = w.HTML()
        self.download = w.HTML()
        self.original = preview_widget()
        self.edited = preview_widget()
        self.details = w.HTML()
        self.hint = w.HTML()
        self.mode.observe(self._mode_changed, names="value")
        self._mode_changed(None)
        self.upload.observe(self._uploaded, names="value")
        self.example.on_click(lambda _: self.load(sample_photo()))
        self.clear.on_click(lambda _: self.load(None))
        self.apply.on_click(self._apply)
        self.undo.on_click(lambda _: self._show(*self.state.undo()))
        self.redo.on_click(lambda _: self._show(*self.state.redo()))
        self.reset.on_click(lambda _: self._show(*self.state.reset()))
        self.prepare.on_click(self._export)
        def panel(title, widget):
            return w.VBox([w.HTML(f"<b>{title}</b>"), widget],
                          layout=w.Layout(flex="1 1 270px", padding="6px", min_width="0"))
        self.view = w.VBox([
            w.HTML('<div style="background:#13263e;color:white;padding:14px 18px;border-radius:8px">'
                   '<b style="font-size:21px">LumixAgent</b> &nbsp; / &nbsp; Photo editor</div>'),
            row(self.upload, self.example, self.clear), self.details,
            row(panel("Original", self.original), panel("Current edit", self.edited)),
            self.mode, self.hint, self.text,
            row(self.apply, self.undo, self.redo, self.reset, self.prepare),
            self.status, self.download,
        ], layout=w.Layout(width="100%", max_width="1050px"))
        self._show(self.state, "Open a photo or try the sample.")

    def _mode_changed(self, change):
        if self.mode.value == "Local":
            self.hint.value = "Offline. Enter up to four commands, separated by <code>;</code>."
        else:
            self.hint.value = ("<b>Gemini</b> sends your instruction and tool results to Google. "
                               "Charges may apply. Your photo stays local.")

    def _uploaded(self, change):
        if change["new"]:
            self.load(change["new"][0]["content"])
            self.upload.value = ()

    def load(self, source):
        self._show(*self.state.load(source))

    def _apply(self, _):
        self.apply.disabled = True
        try:
            self._show(*self.state.apply(self.text.value, use_gemini=self.mode.value == "Gemini"))
        finally:
            self.apply.disabled = False

    def _show(self, state, message):
        if state.original is not self.state.original:
            self.original.value = preview(state.original)
        if state.current is not self.state.current:
            self.edited.value = preview(state.current)
            self.download.value = ""
        self.state = state
        self.status.value = escape(message)
        self.undo.disabled, self.redo.disabled = not state.history, not state.future
        self.prepare.disabled = self.reset.disabled = state.current is None
        self.details.value = "" if state.current is None else (
            f"<b>{state.current.width} × {state.current.height}</b> px"
            f" &nbsp; · &nbsp; {len(state.history)} undo &nbsp; · &nbsp; {len(state.future)} redo")

    def _export(self, _):
        link, message = download_link(self.state)
        self.download.value = link
        self.status.value = escape(message)

    def save_png(self):
        """Fallback when a notebook frontend blocks inline download links."""
        data = self.state.export()
        directory = Path("exports")
        directory.mkdir(exist_ok=True)
        path = directory / f"LumixAgent_{uuid4().hex[:12]}.png"
        with path.open("xb") as file:
            file.write(data)
        return path.resolve()
