"""Start the optional Gradio interface on loopback and verify its response."""
import os
from urllib.request import urlopen

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
os.environ.pop("GEMINI_API_KEY", None)

from app import build_app


def main():
    demo = build_app()
    try:
        _, url, _ = demo.launch(server_name="127.0.0.1", share=False,
                                prevent_thread_lock=True, quiet=True, inbrowser=False)
        with urlopen(url, timeout=15) as page:
            assert page.status == 200 and page.read()
    finally:
        demo.close()
    print("Gradio served the local interface.")


if __name__ == "__main__":
    main()
