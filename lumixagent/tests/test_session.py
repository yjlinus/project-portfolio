import base64
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import pytest
from PIL import Image

import app
from editor import Editor, MAX_HISTORY, download_link
from engine import EditError


@pytest.mark.parametrize("bad", [b"", b"bad bytes", b"\x89PNG\r\n", object(), "photo.png"])
def test_invalid_upload_keeps_session(session, bad):
    state, msg = session.load(bad)
    assert state is session and msg


def test_no_upload():
    state = Editor()
    assert state.apply("square")[0] is state
    assert state.undo()[0] is state and state.redo()[0] is state
    assert state.reset()[0] is state and download_link(state)[0] == ""
    with pytest.raises(EditError, match="Upload"):
        state.export()


@pytest.mark.parametrize("text", ["", "  ", None, "x" * 1201, "unknown", "rotate; ",
                                  "rotate; border 0 blue", "square; vivid; flip vertical; rotate; blur 2"])
def test_invalid_chain_is_atomic(session, text):
    before = session.export()
    result, msg = session.apply(text)
    assert result is session and result.export() == before and not result.history and msg


def test_four_edits_one_undo_redo_and_reset(session):
    before = session.export()
    updated, _ = session.apply("square; rotate; vivid; border 5 blue")
    assert updated.current.size == (330, 330) and len(updated.history) == 1
    restored, _ = updated.undo()
    assert restored.export() == before
    redone, _ = restored.redo()
    assert redone.export() == updated.export()
    reset, _ = redone.reset()
    assert reset.export() == before and not reset.history and not reset.future


def test_new_branch_discards_redo(session):
    changed = session.apply("square")[0]
    undone = changed.undo()[0]
    assert undone.future
    other = undone.apply("rotate")[0]
    assert other.current.size == (320, 480) and not other.future


def test_noop_preserves_history(session):
    assert session.apply("brightness 1")[0] is session
    assert session.apply("rotate 180; rotate 180")[0] is session


def test_history_limit_and_memory_budget(session, monkeypatch):
    changed = session
    for _ in range(MAX_HISTORY + 2):
        changed = changed.apply("rotate")[0]
    assert len(changed.history) == MAX_HISTORY
    monkeypatch.setattr("editor.HISTORY_PIXELS", 160000)
    assert len(changed.apply("rotate")[0].history) == 1


def test_upload_replaces_and_clear_removes_all(session):
    changed = session.apply("square")[0]
    fresh = changed.load(Image.new("RGBA", (30, 50)))[0]
    assert fresh.current.size == (30, 50) and not fresh.history
    cleared = fresh.load(None)[0]
    assert cleared.current is cleared.original is cleared.previous_id is None


def test_parallel_sessions_keep_their_own_pixels():
    def worker(color):
        session = Editor().load(Image.new("RGB", (60, 40), color))[0]
        return session.apply("rotate; square; border 3 gold")[0].current.getpixel((4, 4))
    colors = [(i, 124, 255 - i) for i in range(24)]
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(worker, colors)) == colors


def test_export_is_full_resolution_png(session):
    state, _ = session.apply("grayscale; border 4 gold")
    data = state.export()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    with Image.open(BytesIO(data)) as decoded:
        assert decoded.format == "PNG" and decoded.size == (488, 328)
        assert decoded.tobytes() == state.current.tobytes()
    link, _ = download_link(state)
    assert base64.b64decode(link.split("base64,")[1].split('"')[0]) == data


def test_gradio_handlers_use_current_state_and_clear_stale_download(photo):
    state, preview, _, link = app.upload(photo, Editor())
    assert preview.size == (480, 320) and link == ""
    state, preview, _, link = app.apply("square", "Local", state)
    assert preview.size == (320, 320) and link == ""
    assert app.download_link(state)[0]
    state, image, _, link = app.undo(state)
    assert image.size == photo.size and not link
    state, image, _, _ = app.redo(state)
    assert image.width == image.height
    state, image, _, _ = app.reset(state)
    assert image.tobytes() == photo.tobytes()
    assert app.upload(None, state)[1] is None
