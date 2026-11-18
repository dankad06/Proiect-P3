"""PyQt6 este implementarea principală. Acceptăm și instalările locale PySide6."""

try:
    from PyQt6 import QtCore, QtGui, QtSvg, QtWidgets
except ModuleNotFoundError as error:
    if error.name != "PyQt6":
        raise
    try:
        from PySide6 import QtCore, QtGui, QtSvg, QtWidgets
    except ModuleNotFoundError as fallback_error:
        if fallback_error.name != "PySide6":
            raise
        raise SystemExit("Instalează Qt cu: python -m pip install -r interfata/requirements.txt")
