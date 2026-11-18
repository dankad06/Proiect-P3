import sys

from .fereastra import FereastraDispecerat
from .qt import QtWidgets


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    window = FereastraDispecerat()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
