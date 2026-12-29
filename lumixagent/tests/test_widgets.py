from datetime import datetime, timezone
from io import BytesIO

import pytest
from PIL import Image

from engine import png_bytes
from notebook_ui import NotebookEditor


def upload(ui, data):
    ui.upload.value = ({"name": "photo.png", "type": "image/png", "size": len(data),
                        "content": memoryview(data), "last_modified": datetime.now(timezone.utc)},)


def test_full_notebook_button_workflow(photo, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ui = NotebookEditor()
    assert ui.prepare.disabled and ui.undo.disabled and ui.mode.value == "Local"
    data = png_bytes(photo)
    upload(ui, data)
    assert ui.original.value == ui.edited.value and ui.original.value
    ui.text.value = "rotate; vivid"
    ui.apply.click()
    assert ui.state.current.size == (320, 480) and not ui.undo.disabled
    ui.prepare.click()
    assert "data:image/png;base64" in ui.download.value
    first = ui.save_png()
    assert first.read_bytes() == ui.state.export()
    assert ui.save_png() != first
    ui.undo.click()
    assert ui.state.export() == data and not ui.download.value and not ui.redo.disabled
    ui.redo.click()
    assert ui.state.export() == first.read_bytes()
    ui.reset.click()
    assert ui.state.export() == data and ui.undo.disabled and ui.redo.disabled
    ui.clear.click()
    assert ui.state.current is None and not ui.original.value and not ui.edited.value


def test_sample_and_invalid_upload():
    ui = NotebookEditor()
    ui.example.click()
    assert ui.state.current.size == (640, 420)
    before = ui.state
    upload(ui, b"not an image")
    assert ui.state is before and "cannot read" in ui.status.value.lower()
    ui.text.value = "square; vivid; border 8 white"
    ui.apply.click()
    assert ui.state.current.size == (436, 436)


def test_non_destructive_preview_and_status_escaping():
    ui = NotebookEditor()
    ui.load(Image.new("RGB", (1920, 1080), "blue"))
    with Image.open(BytesIO(ui.edited.value)) as thumb:
        assert thumb.width <= 640 and thumb.height <= 400
    assert ui.state.current.size == (1920, 1080)
    ui._show(ui.state, "<script>alert(1)</script>")
    assert "<script>" not in ui.status.value
    ui.mode.value = "Gemini"
    assert "Google" in ui.hint.value


@pytest.mark.parametrize("size", [(1650, 2048), (2048, 1650)])
def test_comparison_preserves_aspect_ratio_and_export_size(size):
    ui = NotebookEditor()
    ui.load(Image.new("RGB", size, "#357890"))
    ui.text.value = "square; vivid; border 8 white"
    ui.apply.click()
    for widget in (ui.original, ui.edited):
        assert widget.layout.object_fit == "contain"
        assert widget.layout.object_position == "center center"
    with Image.open(BytesIO(ui.original.value)) as original:
        assert original.width / original.height == pytest.approx(size[0] / size[1], abs=0.003)
    with Image.open(BytesIO(ui.edited.value)) as edited:
        assert edited.width == edited.height
    with Image.open(BytesIO(ui.state.export())) as result:
        assert result.size == (1666, 1666)
        assert result.getpixel((7, 8)) == (255, 255, 255)
        assert result.getpixel((8, 8)) != (255, 255, 255)
    assert ui.state.original.size == size
