"""Optional Gradio front end. Run with python app.py after installing the extras."""
from editor import Editor, download_link


def view(state, message):
    # Every state action clears the old download link to avoid stale exports.
    return state, state.current, message, ""


def upload(photo, state):
    return view(*state.load(photo))


def apply(text, mode, state):
    return view(*state.apply(text, use_gemini=(mode == "Gemini")))


def undo(state):
    return view(*state.undo())


def redo(state):
    return view(*state.redo())


def reset(state):
    return view(*state.reset())


def build_app():
    import gradio as gr

    with gr.Blocks(title="LumixAgent | Photo editor") as demo:
        state = gr.State(Editor())
        gr.Markdown("# LumixAgent\nEdit a photo locally or enable Gemini for natural language.")
        with gr.Row():
            photo = gr.Image(type="pil", sources=["upload"], label="Original photo", height=370)
            result = gr.Image(type="pil", format="png", label="Current edit", interactive=False, height=370)
        mode = gr.Radio(["Local", "Gemini"], value="Local", label="Editing mode",
                        info="Gemini sends instructions and tool results to Google. Charges may apply.")
        prompt = gr.Textbox(label="Instruction", placeholder="square; vivid; border 8 white")
        gr.Markdown("**Local** · Try square, rotate, grayscale or vivid. Combine up to four commands.")
        with gr.Row():
            submit = gr.Button("Apply instruction", variant="primary")
            back = gr.Button("Undo")
            forward = gr.Button("Redo")
            restore = gr.Button("Reset")
            export = gr.Button("Prepare PNG download")
        status = gr.Textbox(label="Status", interactive=False)
        link = gr.HTML()
        outputs = [state, result, status, link]
        photo.change(upload, [photo, state], outputs)
        submit.click(apply, [prompt, mode, state], outputs)
        prompt.submit(apply, [prompt, mode, state], outputs)
        back.click(undo, state, outputs)
        forward.click(redo, state, outputs)
        restore.click(reset, state, outputs)
        export.click(download_link, state, [link, status])
    return demo


if __name__ == "__main__":
    build_app().launch(share=False, server_name="127.0.0.1")
