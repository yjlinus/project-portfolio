"""Run all notebook code in an isolated, in-process IPython kernel."""
import os
from pathlib import Path

import nbformat
from ipykernel.inprocess.manager import InProcessKernelManager


def main():
    os.environ.pop("GEMINI_API_KEY", None)
    notebook = nbformat.read(Path(__file__).with_name("lumixagent.ipynb"), as_version=4)
    nbformat.validate(notebook)
    manager = InProcessKernelManager()
    manager.start_kernel()
    try:
        shell = manager.kernel.shell
        count = 0
        for cell in notebook.cells:
            if cell.cell_type == "code":
                count += 1
                shell.run_cell(cell.source).raise_error()
        ui = shell.user_ns["studio"]
        ui.example.click()
        ui.text.value = "square; vivid; border 8 white"
        ui.apply.click()
        assert ui.state.current.size == (436, 436)
        ui.prepare.click()
        assert "data:image/png;base64" in ui.download.value
        ui.undo.click()
        assert ui.state.current.size == (640, 420)
        ui.redo.click()
        assert ui.state.current.size == (436, 436)
        ui.reset.click()
        assert ui.state.current.size == (640, 420)
        ui.clear.click()
        assert ui.state.current is None
        print(f"Notebook passed. Executed {count} code cells and checked the editor controls.")
    finally:
        manager.shutdown_kernel()


if __name__ == "__main__":
    main()
