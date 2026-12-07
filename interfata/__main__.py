import sys

from . import __version__
from .componente import ASSETS, BalonInfo, tema_luminoasa
from .fereastra import FereastraDispecerat
from .qt import QtGui, QtWidgets


def main():
    if sys.platform == "win32":
        # Identitate proprie în Windows: iconița și numele aplicației în bara de activități, nu cele ale Python.
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EcoSpeed.EcoRouteDispatcher")
        except (AttributeError, OSError):
            pass
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("EcoRoute Dispatcher")
    app.setOrganizationName("EcoSpeed Courier")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QtGui.QIcon(str(ASSETS / "emblema.svg")))
    tema_luminoasa(app)
    BalonInfo.instaleaza(app)
    window = FereastraDispecerat()
    window.afiseaza()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
