# LumixAgent

[Open the image editor](lumixagent.ipynb)

The editor sends a text instruction to Gemini, then dispatches recognised function calls to 14 local Pillow tools. Gradio provides previews, undo, reset and PNG export. Each instruction can trigger up to four tool calls.

## Try it

1. Open a fresh, private notebook session. Review the installation cell before running it because it reinstalls Pillow.
2. Store a Gemini key as `GEMINI_API_KEY` in Colab Secrets or enter it at the hidden prompt. Keep credentials out of notebook cells and outputs. Confirm that the configured model is available for your account.
3. Execute the cells in order. The sample cell generates a test image, adjusts brightness, applies a filter and crops it to portrait format.
4. In the Gradio interface, upload a non-sensitive image and try “Crop to a square and slightly increase contrast.” Check the preview and undo or export the result.

The Gemini workflow sends prompts and tool results to an external service. API usage may incur fees. The image state is shared within the Python runtime, so use a single-user session.
