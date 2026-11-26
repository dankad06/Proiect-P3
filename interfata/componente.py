"""Componente vizuale refolosibile (carduri, pastile, iconițe, tabel, grafic de altitudine)."""

from __future__ import annotations

from pathlib import Path

from .qt import QtCore, QtGui, QtSvg, QtWidgets as W, Signal

ASSETS = Path(__file__).parent / "assets"
Qt = QtCore.Qt

# Iconițe liniare 24×24 (stil Lucide), desenate cu culoarea cerută.
ICONITE = {
    "harta": "M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15",
    "colet": "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10 M7.5 4.5l9 5",
    "depozit": "M3 10l9-7 9 7v11H3z M9 21v-7h6v7",
    "zone": "M12 3l10 5-10 5L2 8z M3 12l9 5 9-5 M3 16l9 5 9-5",
    "ruta": "M6 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z M18 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4z M8 17h7.5a3.5 3.5 0 0 0 0-7h-7a3.5 3.5 0 0 1 0-7H16",
    "vreme": "M6.5 19a4.5 4.5 0 0 1 0-9h.8a6 6 0 0 1 11.5.8A4.2 4.2 0 0 1 18 19z",
    "soare": "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M12 2v2 M12 20v2 M4.9 4.9l1.4 1.4 M17.7 17.7l1.4 1.4 M2 12h2 M20 12h2 M4.9 19.1l1.4-1.4 M17.7 6.3l1.4-1.4",
    "ploaie": "M6.5 15a4.5 4.5 0 0 1 0-9h.8a6 6 0 0 1 11.5.8A4.2 4.2 0 0 1 18 15z M8 18l-1 3 M12 18l-1 3 M16 18l-1 3",
    "zapada": "M6.5 15a4.5 4.5 0 0 1 0-9h.8a6 6 0 0 1 11.5.8A4.2 4.2 0 0 1 18 15z M8 19h.01 M12 19h.01 M16 19h.01 M10 22h.01 M14 22h.01",
    "export": "M12 3v12 M7.5 10.5L12 15l4.5-4.5 M4 16v4h16v-4",
    "magie": "M15 4V2 M15 16v-2 M8 9h2 M20 9h2 M17.8 11.8L19 13 M15 9h.01 M17.8 6.2L19 5 M3 21l9-9 M12.2 6.2L11 5",
    "grup": "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M22 21v-2a4 4 0 0 0-3-3.9 M16 3.1a4 4 0 0 1 0 7.8",
    "ceas": "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z M12 6v6l4 2",
    "munte": "M8 3l4 8 5-5 5 15H2z",
    "vant": "M17.7 7.7A2.5 2.5 0 1 1 19.5 12H2 M9.6 4.6A2 2 0 1 1 11 8H2 M12.6 19.4A2 2 0 1 0 14 16H2",
    "picatura": "M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5S5 13 5 15a7 7 0 0 0 7 7z",
    "puzzle": "M19.4 14.9c-.3.6.1 1.3.8 1.3h.3a1.5 1.5 0 0 1 1.5 1.5V20a2 2 0 0 1-2 2h-2.3a1.5 1.5 0 0 1-1.5-1.5v-.3c0-.7-.7-1.1-1.3-.8a2.5 2.5 0 1 1 0-4.6c.6.3 1.3-.1 1.3-.8v-.3A1.5 1.5 0 0 1 17.7 12H20 M4 22a2 2 0 0 1-2-2v-2.3A1.5 1.5 0 0 1 3.5 16h.3c.7 0 1.1-.7.8-1.3a2.5 2.5 0 1 1 4.6 0c-.3.6.1 1.3.8 1.3h.3a1.5 1.5 0 0 1 1.5 1.5V20a2 2 0 0 1-2 2z M2 4a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z",
    "tinta": "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z M12 18a6 6 0 1 0 0-12 6 6 0 0 0 0 12z M12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
    "frunza": "M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.2 2 8 0 5.5-4.8 10-10 10z M2 21c0-3 1.9-5.4 5.2-6",
    "bicicleta": "M5.5 21a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z M18.5 21a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z M15 6a1 1 0 1 0 0-2 1 1 0 0 0 0 2z M12 17.5V14l-3-3 4-3 2 3h2",
    "reincarca": "M21 12a9 9 0 0 1-15 6.7L3 16 M3 12a9 9 0 0 1 15-6.7L21 8 M21 3v5h-5 M3 21v-5h5",
}


def tema_luminoasa(app: W.QApplication):
    """Paletă luminoasă fixă, ca aplicația să arate la fel și când Windows e în modul întunecat."""
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    paleta = QtGui.QPalette()
    R = QtGui.QPalette.ColorRole
    for rol, culoare in ((R.Window, "#f3f8f1"), (R.WindowText, "#1f3327"), (R.Base, "#ffffff"),
                         (R.AlternateBase, "#f7fbf5"), (R.Text, "#1f3327"), (R.Button, "#ffffff"),
                         (R.ButtonText, "#1f3327"), (R.Highlight, "#d9f0d4"), (R.HighlightedText, "#1f3327"),
                         (R.ToolTipBase, "#ffffff"), (R.ToolTipText, "#1f3327"), (R.PlaceholderText, "#7b8a80")):
        paleta.setColor(rol, QtGui.QColor(culoare))
    app.setPalette(paleta)


def icoana(nume: str, culoare: str = "#2c6b3f", marime: int = 20, grosime: float = 1.8) -> QtGui.QIcon:
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path d="{ICONITE[nume]}" fill="none" stroke="{culoare}" stroke-width="{grosime}" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    renderer = QtSvg.QSvgRenderer(svg.encode())
    pixmap = QtGui.QPixmap(marime * 2, marime * 2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(2)
    return QtGui.QIcon(pixmap)


def imagine_icoana(nume: str, culoare: str = "#2c6b3f", marime: int = 18) -> W.QLabel:
    label = W.QLabel()
    label.setPixmap(icoana(nume, culoare, marime).pixmap(QtCore.QSize(marime, marime), 2.0))
    label.setFixedSize(marime, marime)
    return label


def text_label(text: str, rol: str = "", wrap: bool = False) -> W.QLabel:
    label = W.QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if rol:
        label.setObjectName(rol)
    label.setWordWrap(wrap)
    return label


def card(rol: str = "card", margini=(18, 16, 18, 16), spatiu: int = 12,
         umbra: bool = True) -> tuple[W.QFrame, W.QVBoxLayout]:
    """Card alb rotunjit. Fără umbră pentru carduri cu QWebEngineView: efectele grafice îl lasă gol."""
    frame = W.QFrame()
    frame.setObjectName(rol)
    if umbra:
        efect = W.QGraphicsDropShadowEffect(frame)
        efect.setBlurRadius(28)
        efect.setOffset(0, 6)
        efect.setColor(QtGui.QColor(40, 90, 50, 28))
        frame.setGraphicsEffect(efect)
    layout = W.QVBoxLayout(frame)
    layout.setContentsMargins(*margini)
    layout.setSpacing(spatiu)
    return frame, layout


def titlu_card(text: str, simbol: str, detaliu: str = "") -> W.QHBoxLayout:
    row = W.QHBoxLayout()
    row.setSpacing(10)
    row.addWidget(imagine_icoana(simbol, "#2f9e44", 20))
    row.addWidget(text_label(text, "titluCard"))
    if detaliu:
        row.addWidget(text_label(detaliu, "detaliuCard"))
    row.addStretch()
    return row


def buton(text: str, simbol: str | None = None, rol: str = "", culoare: str = "#2c6b3f") -> W.QPushButton:
    b = W.QPushButton(text)
    if rol:
        b.setObjectName(rol)
    if simbol:
        b.setIcon(icoana(simbol, culoare, 18))
        b.setIconSize(QtCore.QSize(18, 18))
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def separator(vertical: bool = False) -> W.QFrame:
    linie = W.QFrame()
    linie.setObjectName("separator")
    if vertical:
        linie.setFixedWidth(1)
    else:
        linie.setFixedHeight(1)
    return linie


class Pastila(W.QLabel):
    """Etichetă rotunjită colorată (zonă, stare, status modul)."""

    def __init__(self, text: str = "", culoare: str = "#2f9e44", punct: bool = False):
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.seteaza(text, culoare, punct)

    def seteaza(self, text: str, culoare: str, punct: bool = False):
        c = QtGui.QColor(culoare)
        self.setText(("● " if punct else "") + text)
        self.setStyleSheet(
            f"background: rgba({c.red()},{c.green()},{c.blue()},0.13); color: {c.darker(135).name()};"
            f"border: 1px solid rgba({c.red()},{c.green()},{c.blue()},0.35); border-radius: 10px;"
            "padding: 2px 10px; font-size: 12px; font-weight: 600;")
        # sizeHint-ul se calculează înainte de aplicarea stilului, așa că fixăm lățimea din metrica fontului
        font = QtGui.QFont(self.font())
        font.setPixelSize(12)
        font.setWeight(QtGui.QFont.Weight.DemiBold)
        self.setMinimumWidth(QtGui.QFontMetrics(font).horizontalAdvance(self.text()) + 26)


class Indicator(W.QWidget):
    """Iconiță + etichetă mică + valoare mare (ETA, distanță, urcare...)."""

    def __init__(self, simbol: str, eticheta: str, valoare: str = "—"):
        super().__init__()
        row = W.QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(9)
        row.addWidget(imagine_icoana(simbol, "#2f9e44", 22), 0, Qt.AlignmentFlag.AlignTop)
        col = W.QVBoxLayout()
        col.setSpacing(1)
        col.addWidget(text_label(eticheta, "mic"))
        self.valoare = text_label(valoare, "valoare")
        col.addWidget(self.valoare)
        row.addLayout(col, 1)

    def seteaza(self, valoare: str):
        self.valoare.setText(valoare)


class ProfilAltitudine(W.QWidget):
    """Grafic de tip arie pentru profilul de altitudine al rutei."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(56)
        self.valori: tuple[float, ...] = ()

    def seteaza(self, valori):
        self.valori = tuple(valori)
        self.update()

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(2, 4, -2, -2)
        if len(self.valori) < 2:
            p.setPen(QtGui.QPen(QtGui.QColor("#c9d8c6"), 1.2, Qt.PenStyle.DashLine))
            p.drawLine(QtCore.QPointF(r.left(), r.bottom() - 6), QtCore.QPointF(r.right(), r.bottom() - 6))
            p.setPen(QtGui.QColor("#7c8d81"))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, "Profilul apare după generarea rutei")
            return
        lo, hi = min(self.valori), max(self.valori)
        span = max(hi - lo, 1.0)
        n = len(self.valori) - 1
        puncte = [QtCore.QPointF(r.left() + r.width() * i / n, r.bottom() - (v - lo) / span * r.height() * 0.9)
                  for i, v in enumerate(self.valori)]
        cale = QtGui.QPainterPath(QtCore.QPointF(r.left(), r.bottom()))
        for pt in puncte:
            cale.lineTo(pt)
        cale.lineTo(r.right(), r.bottom())
        grad = QtGui.QLinearGradient(0, r.top(), 0, r.bottom())
        grad.setColorAt(0, QtGui.QColor(72, 180, 72, 120))
        grad.setColorAt(1, QtGui.QColor(72, 180, 72, 10))
        p.fillPath(cale, grad)
        p.setPen(QtGui.QPen(QtGui.QColor("#3fae4a"), 2))
        p.drawPolyline(QtGui.QPolygonF(puncte))


class Tabel(W.QTableWidget):
    """Tabel cu mesaj afișat peste el când nu are rânduri."""

    def __init__(self, coloane: list[str], mesaj_gol: str, extinsa: int | None = None):
        """`extinsa` = coloana care ocupă spațiul rămas; celelalte se potrivesc conținutului."""
        super().__init__(0, len(coloane))
        self.setHorizontalHeaderLabels(coloane)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(40)
        antet = self.horizontalHeader()
        self.extinsa = extinsa
        if extinsa is None:
            antet.setSectionResizeMode(W.QHeaderView.ResizeMode.Stretch)
        else:
            antet.setSectionResizeMode(W.QHeaderView.ResizeMode.Fixed)
            antet.setSectionResizeMode(extinsa, W.QHeaderView.ResizeMode.Stretch)
        antet.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        antet.setHighlightSections(False)
        self.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setFrameShape(W.QFrame.Shape.NoFrame)
        self.mesaj_gol = mesaj_gol

    def umple(self, randuri: list[list], mesaj_gol: str | None = None):
        """Fiecare celulă poate fi text sau un QWidget (ex. o Pastila)."""
        if mesaj_gol is not None:
            self.mesaj_gol = mesaj_gol
        self.clearContents()
        self.setRowCount(len(randuri))
        antet = self.horizontalHeader()
        latimi = [antet.sectionSizeFromContents(j).width() + 8 for j in range(self.columnCount())]
        fm = self.fontMetrics()
        for i, rand in enumerate(randuri):
            for j, valoare in enumerate(rand):
                if isinstance(valoare, W.QWidget):
                    gazda = W.QWidget()
                    l = W.QHBoxLayout(gazda)
                    l.setContentsMargins(8, 0, 8, 0)
                    valoare.setFixedHeight(24)
                    l.addWidget(valoare, 0, Qt.AlignmentFlag.AlignVCenter)
                    l.addStretch()
                    self.setCellWidget(i, j, gazda)
                    latimi[j] = max(latimi[j], valoare.sizeHint().width() + 22)
                else:
                    self.setItem(i, j, W.QTableWidgetItem(str(valoare)))
                    latimi[j] = max(latimi[j], fm.horizontalAdvance(str(valoare)) + 28)
        # Qt nu ține cont de widget-urile din celule la ResizeToContents, așa că măsurăm noi.
        if self.extinsa is not None:
            for j, latime in enumerate(latimi):
                if j != self.extinsa:
                    self.setColumnWidth(j, latime)
        self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.rowCount() == 0:
            p = QtGui.QPainter(self.viewport())
            p.setPen(QtGui.QColor("#6b7d71"))
            p.drawText(self.viewport().rect().adjusted(16, 8, -16, -8),
                       Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.mesaj_gol)


class ElementZona(W.QFrame):
    """Rând clicabil din lista „Comenzi grupate”."""

    apasat = Signal(str)

    def __init__(self, id_zona: str, culoare: str, detalii: str, ruta: str):
        super().__init__()
        self.id_zona = id_zona
        self.setObjectName("elementZona")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        row = W.QHBoxLayout(self)
        row.setContentsMargins(12, 9, 12, 9)
        row.setSpacing(11)
        punct = W.QLabel()
        punct.setFixedSize(14, 14)
        punct.setStyleSheet(f"background: {culoare}; border-radius: 7px;")
        row.addWidget(punct)
        col = W.QVBoxLayout()
        col.setSpacing(1)
        col.addWidget(text_label(f"Zona {id_zona}", "numeZona"))
        col.addWidget(text_label(detalii, "mic"))
        row.addLayout(col, 1)
        row.addWidget(Pastila(ruta, "#2f9e44" if ruta != "fără rută" else "#7b8a80"))

    def seteaza_activ(self, activ: bool):
        self.setProperty("activ", activ)
        self.style().unpolish(self)
        self.style().polish(self)

    def mouseReleaseEvent(self, event):
        self.apasat.emit(self.id_zona)


class Lucrator(QtCore.QRunnable):
    """Rulează o funcție pe un fir separat ca interfața să nu înghețe (DB, API, A*)."""

    class _Semnale(QtCore.QObject):
        gata = Signal(object)
        eroare = Signal(object)

    def __init__(self, functie, *args):
        super().__init__()
        self.functie, self.args = functie, args
        self.semnale = Lucrator._Semnale()

    def run(self):
        try:
            rezultat = self.functie(*self.args)
        except Exception as exc:  # raportăm orice eroare a modulelor în interfață
            self.semnale.eroare.emit(exc)
        else:
            self.semnale.gata.emit(rezultat)
