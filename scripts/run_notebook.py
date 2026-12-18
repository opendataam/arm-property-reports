import sys
import tempfile
import time
from pathlib import Path

import nbformat
from jupyter_client.kernelspec import KernelSpecManager
from nbclient import NotebookClient
from nbformat.sign import NotebookNotary
from traitlets.config import Config

ROOT = Path(__file__).resolve().parents[1]


def run(path: Path) -> None:
    notebook = nbformat.read(path, as_version=4)
    config = Config()
    if sys.platform != "win32":
        config.KernelManager.transport = "ipc"
        config.KernelManager.ip = str(Path(tempfile.mkdtemp(prefix="nbkernel-")) / "kernel")
    started = time.monotonic()
    NotebookClient(
        notebook, config=config, timeout=600, kernel_name="python3", record_timing=False,
        resources={"metadata": {"path": str(path.parent)}},
    ).execute()
    for cell in notebook.cells:
        cell.metadata.pop("execution", None)
    spec = KernelSpecManager().get_kernel_spec("python3")
    notebook.metadata["kernelspec"] = {"display_name": spec.display_name, "language": spec.language, "name": "python3"}
    NotebookNotary().sign(notebook)
    nbformat.write(notebook, path)
    print(f"{path}: executed in {time.monotonic() - started:.0f}s; outputs saved; notebook trusted")


if __name__ == "__main__":
    paths = [Path(value) for value in sys.argv[1:]] or sorted(ROOT.glob("docs/*/examples.ipynb"))
    if not paths:
        raise SystemExit("No notebooks found; run python scripts/generate_notebooks.py first")
    for notebook_path in paths:
        run(notebook_path)
