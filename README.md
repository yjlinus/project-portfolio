# Josiah Linus Yerrakonda · Project portfolio

Three Python notebooks covering structured data, image processing and computer vision. Each project has its own setup instructions and input requirements.

| Project | Question | Techniques |
| --- | --- | --- |
| [Employee turnover](employee-turnover/) | How do two classifiers compare when employee departures are the minority class? | pandas, scikit-learn pipelines, stratified sampling, ROC AUC |
| [LumixAgent](lumixagent/) | How can a text instruction drive a sequence of image edits? | Pillow, ipywidgets, Gradio, pytest, GitHub Actions |
| [Plant disease classification](plant-disease/) | How does classifying a detected leaf region compare with classifying the whole image? | YOLOv9, MobileNetV2, TensorFlow, OpenCV |

## Getting started

Use a separate Python 3.12 environment for each project. Open the corresponding guide above for installation and input details.

- **Employee turnover** runs with a local CSV or retrieves a pinned public dataset on first use.
- **LumixAgent** offers 14 offline editing tools with undo, redo and PNG export. An optional Gemini API key enables natural-language instructions. See the [automated tests](lumixagent/TESTING.md).
- **Plant disease classification** requires the original training archive and a matching detector checkpoint.

Each notebook starts with cleared outputs. Datasets, model weights, secrets and generated models stay out of version control.
