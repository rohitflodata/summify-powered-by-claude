"""Build standalone Summify.exe using PyInstaller.

Usage:
    uv run build.py
    # or: .venv\\Scripts\\python.exe build.py
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    os.chdir(ROOT)
    sep = os.pathsep  # ';' on Windows, ':' on POSIX

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "Summify",
        "--icon",
        "assets/icon.ico",
        "--add-data",
        f"assets{sep}assets",
        "--collect-all",
        "claude_agent_sdk",
        "--collect-all",
        "flet",
        "--collect-all",
        "flet_desktop",
        "--collect-all",
        "docx",
        "app.py",
    ]

    print("Building Summify.exe...")
    subprocess.run(cmd, check=True)
    exe_name = "Summify.exe" if sys.platform == "win32" else "Summify"
    print(f"\nBuild complete: {ROOT / 'dist' / exe_name}")


if __name__ == "__main__":
    main()
