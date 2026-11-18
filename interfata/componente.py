from pathlib import Path

from .qt import QtCore, QtGui, QtSvg, QtWidgets as W


ASSETS = Path(__file__).parent / "assets"
Qt = QtCore.Qt
ICONITE = {
    "harta": "M3 5l6-2 6 3 6-2v15l-6 2-6-3-6 2z M9 3v15 M15 6v15",
    "colet": "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10 M7.5 4.5l9 5",
    "depozit": "M3 10l9-7 9 7v11H3z M7 21V11h10v10 M7 15h10 M7 18h10",
    "zone": "M12 3l10 5-10 5L2 8z M3 12l9 5 9-5 M3 16l9 5 9-5",
    "ruta": "M5 17a2 2 0 1 0 0 4 2 2 0 1 0 0-4z M19 3a2 2 0 1 0 0 4 2 2 0 1 0 0-4z M7 19h7a3.5 3.5 0 0 0 0-7h-4a3.5 3.5 0 0 1 0-7h7",
    "vreme": "M6.5 18a4.5 4.5 0 0 1 0-9h.8a6 6 0 0 1 11.5.8A4.2 4.2 0 0 1 18 18z",
    "export": "M12 3v12 M7.5 10.5L12 15l4.5-4.5 M4 16v4h16v-4",
}


def icoana(nume, culoare="#37654e", marime=20):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path d="{ICONITE[nume]}" fill="none" stroke="{culoare}" stroke-width="1.7" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    renderer = QtSvg.QSvgRenderer(svg.encode())
    pixmap = QtGui.QPixmap(marime * 2, marime * 2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(2)
    return QtGui.QIcon(pixmap)


def text_label(text, rol=""):
    label = W.QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setObjectName(rol)
    return label


def card():
    frame = W.QFrame()
    frame.setObjectName("card")
    layout = W.QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(12)
    return frame, layout


def titlu_card(text, simbol):
    row = W.QHBoxLayout()
    row.setSpacing(9)
    image = W.QLabel()
    image.setPixmap(icoana(simbol).pixmap(QtCore.QSize(18, 18), 2.0))
    row.addWidget(image)
    row.addWidget(text_label(text, "titluCard"))
    row.addStretch()
    return row


class HartaSchematica(W.QWidget):
    def __init__(self):
        super().__init__()
        self.desen = QtSvg.QSvgRenderer(str(ASSETS / "harta.svg"))
        self.setMinimumHeight(158)
        self.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Expanding)
        layout = W.QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stare = text_label("Nicio rută generată", "stareHarta")
        layout.addWidget(stare)

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        forma = QtGui.QPainterPath()
        forma.addRoundedRect(QtCore.QRectF(self.rect()), 8, 8)
        painter.setClipPath(forma)
        size = self.desen.viewBoxF().size()
        size.scale(QtCore.QSizeF(self.size()), Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        rect = QtCore.QRectF(QtCore.QPointF(), size)
        rect.moveCenter(QtCore.QRectF(self.rect()).center())
        self.desen.render(painter, rect)
        painter.end()


class Tabel(W.QWidget):
    """Păstrează antetul vizibil și afișează mesajul gol sub el."""

    def __init__(self, coloane, mesaj):
        super().__init__()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.tabel = W.QTableWidget(0, len(coloane))
        self.tabel.setHorizontalHeaderLabels(coloane)
        self.tabel.verticalHeader().hide()
        self.tabel.horizontalHeader().setSectionResizeMode(W.QHeaderView.ResizeMode.Stretch)
        self.tabel.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.tabel.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabel.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabel.setShowGrid(False)
        self.tabel.setFrameShape(W.QFrame.Shape.NoFrame)
        layout.addWidget(self.tabel)
        self.gol = text_label(mesaj, "tabelGol")
        self.gol.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.gol.setWordWrap(True)
        layout.addWidget(self.gol)
        self.actualizeaza([], mesaj)

    def actualizeaza(self, randuri, mesaj):
        self.tabel.setRowCount(len(randuri))
        for i, rand in enumerate(randuri):
            for j, valoare in enumerate(rand):
                self.tabel.setItem(i, j, W.QTableWidgetItem(str(valoare)))
        self.gol.setText(mesaj)
        self.gol.setVisible(not randuri)
        antet = self.tabel.horizontalHeader().sizeHint().height()
        self.tabel.setMinimumHeight(antet if not randuri else antet + 64)
        self.tabel.setMaximumHeight(16777215 if randuri else antet)
