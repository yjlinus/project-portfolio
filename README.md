# Josiah Linus Yerrakonda · Project portfolio

Three Python notebooks covering structured data, image processing and computer vision. Each project has its own setup instructions and input requirements.

| Project | Question | Techniques |
| --- | --- | --- |
| [Employee turnover](employee-turnover/) | How do two classifiers compare when employee departures are the minority class? | pandas, scikit-learn pipelines, stratified sampling, ROC AUC |
| [LumixAgent](lumixagent/) | How can a text instruction drive a sequence of image edits? | Gemini function calling, Pillow, Gradio |
| [Plant disease classification](plant-disease/) | How does classifying a detected leaf region compare with classifying the whole image? | YOLOv9, MobileNetV2, TensorFlow, OpenCV |

## Getting started

Use a separate Python 3.12 environment for each project. Open the corresponding guide above for installation and input details.

- **Employee turnover** runs with a local CSV or retrieves a pinned public dataset on first use.
- **LumixAgent** includes four offline editing commands. Natural-language requests require a Gemini API key.
- **Plant disease classification** requires the original training archive and a matching detector checkpoint.

Each notebook starts with cleared outputs. Datasets, model weights, secrets and generated models stay out of version control.
