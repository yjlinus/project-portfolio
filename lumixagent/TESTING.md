# LumixAgent test report

Local verification on macOS, 29 December 2026. The test run used Python 3.14, pytest 9.0.3, Pillow 12.3.0, ipywidgets 8.1.7, nbformat 5.10.4 and ipykernel 6.31.0. The suite uses generated test fixtures and requires no account or personal photos.

## What passed locally

| Check | Result | Evidence |
|---|---|---|
| [Image tools](tests/test_tools.py) | 73 passed | Pixel comparisons for edits, all social crops and filters, supported file formats, EXIF orientation, size and argument limits |
| [Session behaviour](tests/test_session.py) | 22 passed | Undo and redo, history limits, parallel sessions, upload replacement, PNG decoding and Gradio callback functions |
| [Gemini simulation](tests/test_gemini.py) | 28 passed | HTTPS request format, follow-up messages, missing keys, timeouts, redirects, HTTP errors, malformed replies, repeated calls and rollback |
| [Notebook widgets](tests/test_widgets.py) | 5 passed | Upload, widget callbacks, sample image, download, file saving and preview proportions for portrait and landscape inputs |
| [Notebook execution](verify_notebook.py) | Passed separately | Notebook schema validation, all three code cells and sample control flow in an in-process IPython kernel |

Each parameterised case is counted once. The PNG test decodes the result and compares full-resolution RGB pixels. The notebook execution check is separate from the 128 pytest cases.

## Regression tests

**1. Invalid rotation.** The original implementation rounded unsupported angles to the nearest supported angle. A request to rotate 45 degrees now fails validation. The test checks that no image change is committed.

**2. A late failure.** A simulated Gemini request first asks for a valid rotation, then returns a timeout or invalid function. The tests compare the exported image before and after the instruction, verify the previous conversation ID and confirm that no partial edits were saved. Requesting a fifth tool also cancels the instruction.

**3. Stretched previews.** The notebook fits the photo within each panel. Two tests start with a 1650 × 2048 image and its landscape equivalent, then apply `square; vivid; border 8 white`. They check the preview dimensions and layout settings, the border and the 1666 × 1666 exported PNG.

## Repeat the checks

From the extracted `lumixagent` folder, run the following in a Python environment with the development dependencies installed.

```bash
python -m pytest -q
python verify_notebook.py
```

For a machine-readable report, run `python -m pytest --junitxml=test-results.xml`.

## Integration checks and limits

The [GitHub Actions workflow](../.github/workflows/lumixagent-tests.yml) runs the suite and notebook on Python 3.12 and 3.14. A separate job installs Gradio on Python 3.12, starts a local server and checks its HTTP response. To repeat that job, install `requirements-optional.txt` and run `python verify_optional.py`.

Local tests call the Gradio handlers directly and exercise the notebook widgets in a kernel. The preview tests check layout settings and pixel dimensions. Browser rendering and the save dialog need a visual check.

The Gemini tests simulate responses, including the HTTP connection, so the suite runs without credentials or charges. A live request requires a valid API key, account quota, connectivity and a supported model.
