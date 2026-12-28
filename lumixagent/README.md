# LumixAgent

[Open the notebook](lumixagent.ipynb)

LumixAgent edits an image in a single-user Gradio session. Pillow handles the pixels, while an optional Gemini integration maps text instructions to a set of 14 image tools.

## Try it without an API key

1. Open a fresh Jupyter environment. From this directory run `python -m pip install -r requirements.txt` and `jupyter lab lumixagent.ipynb`. The first cell checks or installs the application dependencies.
2. Run the cells in order. With no key configured the editor starts in local mode.
3. Upload a test photo. Enter one command at a time, choosing `square`, `rotate`, `vivid` or `grayscale`. Press **Apply instruction**, then try **Undo**, **Reset** or **Prepare PNG download**.

## Use natural language

Set the environment variable or Colab secret `GEMINI_API_KEY` before starting the notebook. Never save a key in the notebook or in Git. For a different supported model, set `GEMINI_MODEL`. Try “Crop to a square and slightly increase contrast.” The model can request up to four tool calls per turn.

This mode sends instructions and tool results to an external API and can incur charges. Use one private session per user since the editing tools share in-memory state. If Colab requires a public tunnel, use local Jupyter instead for private images.

## Checks

All 14 local tools, the four keyless commands, undo, reset and PNG export were exercised with test images. The Gradio interface started locally. The function-calling test used simulated Gemini responses. Live API behaviour and model access remain unverified.
