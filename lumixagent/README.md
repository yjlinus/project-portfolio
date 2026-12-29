# LumixAgent

A photo editor built with Python and Pillow. Use the [Jupyter notebook](lumixagent.ipynb) to compare a photo before and after editing, or launch the optional Gradio interface. All 14 tools run locally. The optional Gemini API translates natural-language instructions into editing commands.

**Quick demo** · Run all notebook cells, select **Try sample**, enter `square; vivid; border 8 white` and click **Apply**. The built-in 640 × 420 test image becomes a 436 × 436 framed photo. Undo restores the original in one step.

## What happens when something fails?

Suppose a request rotates the image, then asks for an unsupported operation. LumixAgent only commits the new photo once the whole instruction succeeds. A failed instruction leaves the image, undo history and previous Gemini interaction ID intact. More than four steps, simultaneous tool calls, repeated call IDs and invalid arguments are rejected. The editor keeps session data separate and caps each undo or redo stack at ten entries and 32 million pixels.

| Release checks | Cases |
|---|---:|
| Tools, file decoding and parameter validation | 73 |
| Session state, export and Gradio event handlers | 22 |
| Gemini request formatting, simulated responses and errors | 28 |
| Notebook widgets and preview proportions | 5 |
| **Local pytest total** | **128 passed** |

[Testing notes and limitations](TESTING.md) · [Test source](tests/) · [GitHub Actions workflow](../.github/workflows/lumixagent-tests.yml)

## Run in Jupyter

Open the whole project directory. Keep the notebook beside its Python modules and `tools.json`. If JupyterLab, Pillow and ipywidgets are already available, open the notebook and choose **Run → Run All Cells**. For a fresh macOS or Linux environment, start in this directory with Python 3.12 or 3.14.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m jupyterlab lumixagent.ipynb
```

Use a JPG, PNG or WebP still image. File inputs are limited to 30 MiB and processed images to 25 megapixels. The editor honours EXIF orientation, converts to RGB and removes input metadata. Transparency and animation are not preserved. The notebook fits each preview into its panel and preserves the proportions of the image. Only the previews are scaled for display. **Prepare PNG** creates a download link for the current full-size result. If your browser blocks it, run `studio.save_png()` in a new cell and open the returned path.

## Local commands

Enter up to four commands per instruction, separated by a semicolon. Command names are case-insensitive. Each successful instruction with changed pixels makes one undo entry. A new edit after undo clears the redo branch. **Reset** returns to the uploaded original and clears history.

| Operation | Example | Accepted values |
|---|---|---|
| Square crop | `square` | Centred on the image |
| Social crop | `crop portrait_4_5` | instagram_square, profile_square, portrait_4_5, story_9_16, landscape_16_9 |
| Rotation | `rotate` or `rotate 180` | Clockwise 90, 180 or 270 degrees |
| Flip | `flip horizontal` | horizontal, vertical |
| Grayscale | `grayscale` | Monochrome RGB |
| Filter | `vivid` or `filter warm` | warm, vintage, cinematic, vivid, cool, sepia, soft |
| Brightness | `brightness 1.15` | 0.3 to 2 |
| Contrast | `contrast 1.1` | 0.5 to 2 |
| Colour saturation | `saturation 0.8` | 0 to 2 |
| Sharpness | `sharpen 1.3` | 0.5 to 3 |
| Blur | `blur 2` | Radius 1 to 15 |
| Auto enhance | `enhance` | Auto contrast, colour and sharpness |
| Border | `border 8 gold` | 2 to 100 whole pixels, white, black, gold, blue or red |
| Resize | `resize 1080` | Maximum side 256 to 2048 pixels, preserves proportions, never enlarges |

## Optional Gradio and Gemini

To run the standalone Gradio interface, use a Python 3.12 environment and run both commands from this folder. The notebook works without Gradio.

```bash
python -m pip install -r requirements-optional.txt
python app.py
```

The Gemini client uses Python’s built-in HTTPS support. To enable it in either interface, set `GEMINI_API_KEY` in the environment before launching the app or kernel. Alternatively, add a Colab secret with that name if working in Colab with the complete project folder. Use `GEMINI_MODEL` to override the default `gemini-3.5-flash-lite` with a model your account can access through the Interactions API. Do not put credentials in the notebook or Git.

Explicitly select **Gemini**. Try “Crop to a square and slightly increase contrast.” This sends text instructions, tool descriptions and results such as image dimensions to Google. The adapter does not upload photo pixels to Gemini. External API usage can incur charges. The upload itself goes to the computer hosting the notebook or Gradio, so use a local environment for private photos. Keep the editor in **Local** mode to avoid Gemini calls.

## Development

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python verify_notebook.py
```

The notebook and Gradio call the same session code in [editor.py](editor.py). [engine.py](engine.py) checks arguments against [tools.json](tools.json) and runs the image operations. [gemini_client.py](gemini_client.py) handles Gemini requests. [notebook_ui.py](notebook_ui.py) and [app.py](app.py) provide the two user interfaces.
