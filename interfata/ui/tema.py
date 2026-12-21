"""Culorile, fontul și fundalul aplicației.

Fontul e Bahnschrift, varianta Microsoft a lui DIN 1451 (literele de pe indicatoarele rutiere). Vine cu
Windows 10/11, are ș și ț cu virgulă și cifre ușor de citit la mărimi mici.
"""

from __future__ import annotations

import random

from .. import config
from ..qt import QtCore, QtGui, QtSvg, QtWidgets as W

Qt = QtCore.Qt
Greutate = QtGui.QFont.Weight

# ------------------------------------------------------------------ culori
CERNEALA = "#07301F"      # textul principal: un verde aproape negru
CERNEALA_2 = "#2B5341"    # textul secundar
VERDE = "#0A5C3B"         # acțiunea principală
VERDE_APASAT = "#07472D"
GRI = "#5C7568"           # comenzi care nu au încă o zonă
ALERTA = "#8F2D0E"        # erori și avertismente (text)
SUS = "#E3F4D6"           # bara de titlu Windows = marginea de sus a gradientului

# Gradientul: lumina vine din stânga sus și se adâncește spre dreapta jos.
_BAZA = ((0.0, "#EAF7D2"), (0.38, "#B4E3B4"), (0.72, "#6CC79A"), (1.0, "#2E9C78"))
# pete difuze: (x, y, rază, culoare, opacitate)
_PETE = ((0.10, 0.02, 0.55, "#F6FBD9", 0.90), (0.95, 0.10, 0.45, "#8FDCA6", 0.75),
         (0.42, 0.98, 0.55, "#7ED3B4", 0.70), (1.00, 0.95, 0.50, "#14795F", 0.55),
         (0.60, 0.45, 0.35, "#C9EFB0", 0.55))


def culoare_zona(index: int) -> str:
    return config.CULORI_ZONE[index % len(config.CULORI_ZONE)]


def cu_alfa(culoare: str | QtGui.QColor, alfa: float) -> QtGui.QColor:
    c = QtGui.QColor(culoare)
    c.setAlphaF(max(0.0, min(1.0, alfa)))
    return c


def _granulatie() -> QtGui.QImage:
    """Zgomot foarte fin: ascunde benzile de culoare care apar la un gradient întins pe tot ecranul."""
    latura, alfa = 128, 7
    date = bytearray()
    for v in random.Random(4).randbytes(latura * latura):
        date += bytes((v * alfa // 255,) * 3 + (alfa,))
    return QtGui.QImage(bytes(date), latura, latura, latura * 4,
                        QtGui.QImage.Format.Format_ARGB32_Premultiplied).copy()


def gradient_verde(latime: int, inaltime: int) -> QtGui.QImage:
    """Fundalul, în pixeli reali. Petele se desenează mic și se măresc: arată ca un blur foarte larg."""
    mic = QtGui.QImage(160, 100, QtGui.QImage.Format.Format_RGB32)
    p = QtGui.QPainter(mic)
    g = QtGui.QLinearGradient(0, 0, 160, 100)
    for pozitie, culoare in _BAZA:
        g.setColorAt(pozitie, QtGui.QColor(culoare))
    p.fillRect(mic.rect(), g)
    for x, y, raza, culoare, opacitate in _PETE:
        g = QtGui.QRadialGradient(QtCore.QPointF(x * 160, y * 100), raza * 160)
        for pozitie, alfa in ((0, 1.0), (0.35, 0.6), (0.7, 0.17), (1, 0.0)):
            g.setColorAt(pozitie, cu_alfa(culoare, alfa * opacitate))
        p.fillRect(mic.rect(), g)
    p.end()

    img = QtGui.QImage(max(1, latime), max(1, inaltime), QtGui.QImage.Format.Format_RGB32)
    p = QtGui.QPainter(img)
    p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
    p.drawImage(QtCore.QRectF(img.rect()), mic)
    sus = QtGui.QLinearGradient(0, 0, 0, inaltime * 0.09)   # se topește în culoarea barei de titlu
    sus.setColorAt(0, QtGui.QColor(SUS))
    sus.setColorAt(1, cu_alfa(SUS, 0))
    p.fillRect(QtCore.QRectF(0, 0, latime, inaltime * 0.09), sus)
    p.fillRect(img.rect(), QtGui.QBrush(_granulatie()))
    p.end()
    return img


# ------------------------------------------------------------------ font și text


def font(px: float, greutate: Greutate = Greutate.Normal) -> QtGui.QFont:
    f = QtGui.QFont()
    f.setFamilies(["Bahnschrift", "DIN Alternate", "Segoe UI Variable", "Segoe UI"])
    f.setPixelSize(round(px))
    f.setWeight(greutate)
    return f


def eticheta(text: str = "", px: int = 14, greutate: Greutate = Greutate.Normal, culoare: str = CERNEALA,
             pe_randuri: bool = False) -> W.QLabel:
    label = W.QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setFont(font(px, greutate))
    paleta = label.palette()
    paleta.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor(culoare))
    label.setPalette(paleta)
    label.setWordWrap(pe_randuri)
    return label


def coloreaza_eticheta(label: W.QLabel, culoare: str):
    paleta = label.palette()
    paleta.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor(culoare))
    label.setPalette(paleta)


def scrie(p: QtGui.QPainter, zona: QtCore.QRectF, text: str, px: float, greutate: Greutate = Greutate.Normal,
          culoare: str | QtGui.QColor = CERNEALA, dreapta: bool = False, centrat: bool = False) -> float:
    """Text pe un rând, tăiat cu „…” dacă nu încape. Întoarce lățimea ocupată."""
    f = font(px, greutate)
    masura = QtGui.QFontMetricsF(f)
    text = masura.elidedText(text, Qt.TextElideMode.ElideRight, zona.width() + 0.5)
    p.setFont(f)
    p.setPen(QtGui.QColor(culoare))
    aliniere = (Qt.AlignmentFlag.AlignRight if dreapta else Qt.AlignmentFlag.AlignHCenter if centrat
                else Qt.AlignmentFlag.AlignLeft)
    p.drawText(zona, aliniere | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine, text)
    return masura.horizontalAdvance(text)


# ------------------------------------------------------------------ iconițe
# Doar acolo unde un cuvânt ar încurca (butoane pătrate, câmpul de căutare). Linii pe o grilă 24 × 24.
ICONITE = {
    "jos": "M6 9l6 6 6-6",
    "inapoi": "M15 5l-7 7 7 7",
    "plus": "M12 5v14 M5 12h14",
    "minus": "M5 12h14",
    "incadreaza": "M4 9V4h5 M15 4h5v5 M20 15v5h-5 M9 20H4v-5",
    "straturi": "M12 4l9 5-9 5-9-5z M3 14l9 5 9-5",
    "cautare": "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13z M20 20l-4.8-4.8",
    "inchide": "M6 6l12 12 M18 6L6 18",
    "bifa": "M5 12.5l4.5 4.5L19 7.5",
}


def deseneaza_icoana(p: QtGui.QPainter, nume: str, zona: QtCore.QRectF, culoare: str | QtGui.QColor = CERNEALA,
                     grosime: float = 2.0):
    c = QtGui.QColor(culoare)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{ICONITE[nume]}" fill="none" '
           f'stroke="{c.name()}" stroke-opacity="{c.alphaF():.3f}" stroke-width="{grosime}" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    QtSvg.QSvgRenderer(svg.encode()).render(p, zona)


# ------------------------------------------------------------------ aplicație și fereastră


def aplica(app: W.QApplication):
    """Paletă luminoasă fixă (aplicația arată la fel și când Windows e în modul întunecat) și stilul QSS."""
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    paleta = QtGui.QPalette()
    R = QtGui.QPalette.ColorRole
    for rol, culoare in ((R.Window, "#EDF7EA"), (R.WindowText, CERNEALA), (R.Base, "#FFFFFF"),
                         (R.Text, CERNEALA), (R.Button, "#FFFFFF"), (R.ButtonText, CERNEALA),
                         (R.Highlight, "#BFE6C8"), (R.HighlightedText, CERNEALA), (R.ToolTipBase, "#F7FCF3"),
                         (R.ToolTipText, CERNEALA), (R.PlaceholderText, CERNEALA_2)):
        paleta.setColor(rol, QtGui.QColor(culoare))
    app.setPalette(paleta)
    app.setFont(font(14))
    app.setStyleSheet(f"""
        QToolTip {{ background: #F7FCF3; color: {CERNEALA}; border: 1px solid #A9CDB2; padding: 5px 8px; }}
        QScrollArea, QAbstractScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: 0; }}
        QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px 0; }}
        QScrollBar::handle:vertical {{ background: rgba(7, 48, 31, 0.28); border-radius: 3px; min-height: 36px; margin: 0 1px; }}
        QScrollBar::handle:vertical:hover {{ background: rgba(7, 48, 31, 0.5); }}
        QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; height: 0; }}
    """)


def coloreaza_bara_titlu(fereastra: W.QWidget, culoare: str = SUS):
    """Windows 11: bara de titlu ia culoarea de sus a gradientului. Pe alte sisteme nu face nimic."""
    import sys
    if sys.platform != "win32":
        return
    try:
        import ctypes

        def colorref(hexa):   # 0x00BBGGRR
            c = QtGui.QColor(hexa)
            return ctypes.c_int(c.red() | (c.green() << 8) | (c.blue() << 16))

        hwnd = ctypes.c_void_p(int(fereastra.winId()))
        for atribut, valoare in ((35, colorref(culoare)), (34, colorref("#7FB89A")), (36, colorref(CERNEALA))):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, atribut, ctypes.byref(valoare), ctypes.sizeof(valoare))
    except (AttributeError, OSError):
        pass


def animatie(parinte: QtCore.QObject, durata: int, la_schimbare,
             curba=QtCore.QEasingCurve.Type.OutCubic) -> QtCore.QVariantAnimation:
    a = QtCore.QVariantAnimation(parinte)
    a.setDuration(durata)
    a.setEasingCurve(curba)
    a.valueChanged.connect(lambda v: la_schimbare(float(v)))
    return a


def porneste(a: QtCore.QVariantAnimation, de_la: float, pana_la: float):
    a.stop()
    a.setStartValue(float(de_la))
    a.setEndValue(float(pana_la))
    a.start()
