import sys

from .componente import tema_luminoasa
from .fereastra import FereastraDispecerat
from .qt import QtWidgets


def main():
    app = QtWidgets.QApplication(sys.argv)
    tema_luminoasa(app)
    window = FereastraDispecerat()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
