"""Importurile Qt într-un singur loc. PyQt6 e implementarea principală; PySide6 merge ca alternativă."""

try:
    from PyQt6 import QtCore, QtGui, QtPrintSupport, QtSvg, QtWidgets
    Signal = QtCore.pyqtSignal
except ModuleNotFoundError as error:
    if error.name != "PyQt6":
        raise
    try:
        from PySide6 import QtCore, QtGui, QtPrintSupport, QtSvg, QtWidgets
        Signal = QtCore.Signal
    except ModuleNotFoundError as fallback_error:
        if fallback_error.name != "PySide6":
            raise
        raise SystemExit("Instalează Qt cu: python -m pip install -r interfata/requirements.txt")

# Harta interactivă (Folium) are nevoie de QtWebEngine. Fără el folosim harta desenată local.
try:
    try:
        from PyQt6 import QtWebEngineWidgets
    except ModuleNotFoundError:
        from PySide6 import QtWebEngineWidgets
except (ModuleNotFoundError, ImportError):
    QtWebEngineWidgets = None
