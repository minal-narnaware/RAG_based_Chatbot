"""Launcher: `python -m src.ui` -> `streamlit run src/ui/app.py`."""

import os
import subprocess
import sys
from pathlib import Path


def main() -> None:
    app = Path(__file__).resolve().parent / "app.py"
    cmd = [sys.executable, "-m", "streamlit", "run", str(app)]
    port = os.environ.get("PORT")
    if port:
        cmd += [
            "--server.address", "0.0.0.0",
            "--server.port", port,
            "--server.headless", "true",
            "--server.enableCORS", "false",
            "--server.enableXsrfProtection", "false",
        ]
    sys.exit(subprocess.call(cmd))


if __name__ == "__main__":
    main()