"""Build a standalone executable for the current OS (Windows / macOS / Linux).

    python3 -m pip install -r requirements.txt pyinstaller
    python3 build.py

Result lands in dist/ (FilipOfPersia.exe, FilipOfPersia.app or FilipOfPersia).
PyInstaller does not cross-compile: run this once on each system.
"""
import sys
import PyInstaller.__main__

args = ["filip_of_persia.py", "--name", "FilipOfPersia", "--onefile", "--windowed", "--noconfirm", "--clean"]
if sys.platform == "darwin":
    args.remove("--onefile")  # a proper .app bundle on macOS
PyInstaller.__main__.run(args)
