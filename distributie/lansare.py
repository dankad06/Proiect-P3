"""Punctul de intrare pentru .exe (PyInstaller nu poate porni direct `python -m interfata`)."""

import sys

from interfata.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
