import sys
from pathlib import Path

import pytest
from PIL import Image

# Also support discovery when pytest is run at the portfolio root.
project = str(Path(__file__).resolve().parents[1])
if project not in sys.path:
    sys.path.insert(0, project)

from editor import Editor


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """No personal key or paid request should be needed to run tests."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.setenv("GRADIO_ANALYTICS_ENABLED", "False")


@pytest.fixture
def photo():
    # Asymmetric and non-uniform, so a wrong rotation or flip is visible.
    im = Image.new("RGB", (480, 320), (80, 110, 125))
    im.paste((225, 48, 71), (0, 0, 140, 180))
    im.paste((8, 118, 240), (165, 12, 405, 190))
    im.putpixel((150, 100), (247, 234, 51))
    return im


@pytest.fixture
def session(photo):
    return Editor().load(photo)[0]
