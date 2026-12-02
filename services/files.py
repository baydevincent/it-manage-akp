"""Utilitas file/OS."""
import os
import subprocess
import sys


def open_path(path: str) -> bool:
    """Buka file/folder dengan aplikasi bawaan OS. Return False jika gagal."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return True
    except Exception:
        return False
