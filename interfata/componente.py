"""Componente vizuale refolosibile.

Stilul „liquid glass”: un fundal luminos cu pete de culoare difuze, peste care stau
suprafețe de sticlă translucide (`Sticla`) cu reflexie în partea de sus și muchie luminoasă.
Qt nu are blur de fundal pentru widget-uri, așa că petele sunt deja foarte difuze: sticla
albă translucidă peste ele dă același efect de „frosted glass”.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from .qt import QtCore, QtGui, QtSvg, QtWidgets as W, Signal

ASSETS = Path(__file__).parent / "assets"
Qt = QtCore.Qt

# ------------------------------------------------------------------ paletă
# Contrastele sunt verificate pe alb (WCAG AA cere 4,5:1 pentru text normal).
ACCENT = "#1F7A36"        # text și iconițe accent · 5,4:1
ACCENT_VIU = "#34C759"    # suprafețe, grafice, puncte (nu pentru text)
TEXT = "#1D1D1F"          # 16,8:1
TEXT_2 = "#5E5E63"        # text secundar · 6,4:1
TEXT_3 = "#8E8E93"        # doar decorativ / dezactivat
ICON = "#3A3A3C"
AVERTISMENT = "#B25000"   # portocaliu închis pentru text · 5,0:1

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
    "panta": "M3 20h18 M3 20l18-12 M15 12v8",
    "vant": "M17.7 7.7A2.5 2.5 0 1 1 19.5 12H2 M9.6 4.6A2 2 0 1 1 11 8H2 M12.6 19.4A2 2 0 1 0 14 16H2",
    "picatura": "M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5S5 13 5 15a7 7 0 0 0 7 7z",
    "puzzle": "M19.4 14.9c-.3.6.1 1.3.8 1.3h.3a1.5 1.5 0 0 1 1.5 1.5V20a2 2 0 0 1-2 2h-2.3a1.5 1.5 0 0 1-1.5-1.5v-.3c0-.7-.7-1.1-1.3-.8a2.5 2.5 0 1 1 0-4.6c.6.3 1.3-.1 1.3-.8v-.3A1.5 1.5 0 0 1 17.7 12H20 M4 22a2 2 0 0 1-2-2v-2.3A1.5 1.5 0 0 1 3.5 16h.3c.7 0 1.1-.7.8-1.3a2.5 2.5 0 1 1 4.6 0c-.3.6.1 1.3.8 1.3h.3a1.5 1.5 0 0 1 1.5 1.5V20a2 2 0 0 1-2 2z M2 4a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z",
    "tinta": "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z M12 18a6 6 0 1 0 0-12 6 6 0 0 0 0 12z M12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
    "frunza": "M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.2 2 8 0 5.5-4.8 10-10 10z M2 21c0-3 1.9-5.4 5.2-6",
    "bicicleta": "M5.5 21a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z M18.5 21a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z M15 6a1 1 0 1 0 0-2 1 1 0 0 0 0 2z M12 17.5V14l-3-3 4-3 2 3h2",
    "reincarca": "M21 12a9 9 0 0 1-15 6.7L3 16 M3 12a9 9 0 0 1 15-6.7L21 8 M21 3v5h-5 M3 21v-5h5",
    "cautare": "M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z M21 21l-4.3-4.3",
    "pin": "M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z M12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
    "alerta": "M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z M12 9v4 M12 17h.01",
    "plus": "M12 5v14 M5 12h14",
    "minus": "M5 12h14",
    "bifa": "M20 6L9 17l-5-5",
    "baza": "M12 8c4.4 0 8-1.3 8-3s-3.6-3-8-3-8 1.3-8 3 3.6 3 8 3z M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5 M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "graf": "M18 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M6 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M18 22a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M8.6 13.5l6.8 4 M15.4 6.5l-6.8 4",
    "ecran": "M3 4h18v12H3z M8 20h8 M12 16v4",
    "sageata": "M5 12h14 M13 6l6 6-6 6",
}


def tema_luminoasa(app: W.QApplication):
    """Paletă luminoasă fixă, ca aplicația să arate la fel și când Windows e în modul întunecat."""
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    paleta = QtGui.QPalette()
    R = QtGui.QPalette.ColorRole
    for rol, culoare in ((R.Window, "#f2f4f3"), (R.WindowText, TEXT), (R.Base, "#ffffff"),
                         (R.AlternateBase, "#f7f8f7"), (R.Text, TEXT), (R.Button, "#ffffff"),
                         (R.ButtonText, TEXT), (R.Highlight, "#d8f0de"), (R.HighlightedText, TEXT),
                         (R.ToolTipBase, "#ffffff"), (R.ToolTipText, TEXT), (R.PlaceholderText, TEXT_3)):
        paleta.setColor(rol, QtGui.QColor(culoare))
    app.setPalette(paleta)
    font = QtGui.QFont("Segoe UI Variable")
    font.setPixelSize(13)
    app.setFont(font)


# ------------------------------------------------------------------ culori


def _luminanta(c: QtGui.QColor) -> float:
    def canal(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * canal(c.red()) + 0.7152 * canal(c.green()) + 0.0722 * canal(c.blue())


def contrast(a: QtGui.QColor, b: QtGui.QColor) -> float:
    la, lb = sorted((_luminanta(a), _luminanta(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def amesteca(culoare: str | QtGui.QColor, fundal: str = "#ffffff", alfa: float = 0.14) -> QtGui.QColor:
    c, f = QtGui.QColor(culoare), QtGui.QColor(fundal)
    return QtGui.QColor(*(round(alfa * x + (1 - alfa) * y) for x, y in
                          zip((c.red(), c.green(), c.blue()), (f.red(), f.green(), f.blue()))))


def culoare_lizibila(culoare: str | QtGui.QColor, fundal: str | QtGui.QColor = "#ffffff",
                     minim: float = 4.5) -> QtGui.QColor:
    """Varianta mai închisă a culorii, cât să treacă de pragul WCAG pe fundalul dat."""
    c, f = QtGui.QColor(culoare), QtGui.QColor(fundal)
    for _ in range(16):
        if contrast(c, f) >= minim:
            break
        c = c.darker(110)
    return c


# ------------------------------------------------------------------ iconițe și text


def font_ui(px: int, greutate: QtGui.QFont.Weight = QtGui.QFont.Weight.Normal) -> QtGui.QFont:
    """Fontul interfeței cu mărime în pixeli. Explicit, ca măsurătorile să nu depindă de fontul moștenit."""
    font = QtGui.QFont()
    font.setFamilies(["Segoe UI Variable", "SF Pro Text", "Segoe UI"])
    font.setPixelSize(px)
    font.setWeight(greutate)
    return font


def icoana(nume: str, culoare: str = ICON, marime: int = 20, grosime: float = 1.8) -> QtGui.QIcon:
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


def imagine_icoana(nume: str, culoare: str = ACCENT, marime: int = 18) -> W.QLabel:
    label = W.QLabel()
    seteaza_icoana(label, nume, culoare, marime)
    label.setFixedSize(marime, marime)
    return label


def seteaza_icoana(label: W.QLabel, nume: str, culoare: str, marime: int):
    label.setPixmap(icoana(nume, culoare, marime).pixmap(QtCore.QSize(marime, marime), 2.0))


def text_label(text: str, rol: str = "", wrap: bool = False) -> W.QLabel:
    label = W.QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if rol:
        label.setObjectName(rol)
    label.setWordWrap(wrap)
    return label


def separator(vertical: bool = False) -> W.QFrame:
    linie = W.QFrame()
    linie.setObjectName("separator")
    if vertical:
        linie.setFixedWidth(1)
    else:
        linie.setFixedHeight(1)
    return linie


class ButonAnimat(W.QPushButton):
    """Buton cu „val” de lumină care pornește din punctul apăsat și cu indicator de încărcare."""

    def __init__(self, text: str = "", raza: float | None = None):
        super().__init__(text)
        self.raza = raza            # None = capsulă (jumătate din înălțime)
        self._centru = QtCore.QPointF()
        self._val = 1.0             # 0 → 1 cât se extinde valul; 1 = nimic de desenat
        self._anim = _animatie(self, 560, self._la_val)
        self._incarca = False
        self._unghi = 0
        self._timer_rotire = QtCore.QTimer(self, interval=16, timeout=self._roteste)
        self._icoana_salvata: QtGui.QIcon | None = None

    def _la_val(self, valoare):
        self._val = valoare
        self.update()

    def mousePressEvent(self, event):
        self._centru = event.position()
        _porneste(self._anim, 0.0, 1.0)
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._centru = QtCore.QPointF(self.rect().center())
            _porneste(self._anim, 0.0, 1.0)
        super().keyPressEvent(event)

    def seteaza_incarcare(self, incarca: bool):
        """Rotiță în locul iconiței cât timp rulează o operație lungă."""
        if incarca == self._incarca:
            return
        self._incarca = incarca
        if incarca:
            self._icoana_salvata = self.icon()
            gol = QtGui.QPixmap(self.iconSize() * 2)
            gol.fill(Qt.GlobalColor.transparent)
            self.setIcon(QtGui.QIcon(gol))
            self._timer_rotire.start()
        else:
            self._timer_rotire.stop()
            if self._icoana_salvata is not None:
                self.setIcon(self._icoana_salvata)
        self.update()

    def _roteste(self):
        self._unghi = (self._unghi + 9) % 360
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._val >= 1 and not self._incarca:
            return
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1)
        raza = r.height() / 2 if self.raza is None else self.raza
        forma = QtGui.QPainterPath()
        forma.addRoundedRect(r, raza, raza)
        p.setClipPath(forma)
        principal = self.objectName() == "principal"
        if self._val < 1:
            c = QtGui.QColor(255, 255, 255) if principal else QtGui.QColor(ACCENT_VIU)
            c.setAlphaF((0.38 if principal else 0.26) * (1 - self._val))
            raza_val = math.hypot(r.width(), r.height()) * (0.12 + 0.88 * self._val)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawEllipse(self._centru, raza_val, raza_val)
        if self._incarca:
            fm = self.fontMetrics()
            continut = fm.horizontalAdvance(self.text()) + self.iconSize().width() + 6
            x = (self.width() - continut) / 2 + self.iconSize().width() / 2
            cerc = QtCore.QRectF(x - 7, self.height() / 2 - 7, 14, 14)
            p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 90) if principal else QtGui.QColor(0, 0, 0, 30), 2))
            p.drawEllipse(cerc)
            p.setPen(QtGui.QPen(QtGui.QColor("white") if principal else QtGui.QColor(ACCENT), 2,
                                Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(cerc, -self._unghi * 16, 100 * 16)


def buton(text: str, simbol: str | None = None, rol: str = "", culoare: str = ICON) -> W.QPushButton:
    b = ButonAnimat(text)
    if rol:
        b.setObjectName(rol)
    if simbol:
        b.setIcon(icoana(simbol, culoare, 18))
        b.setIconSize(QtCore.QSize(17, 17))
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def meniu_sticla(parinte: W.QWidget) -> W.QMenu:
    """Meniu cu colțuri rotunjite reale (fereastră fără ramă, fundal transparent)."""
    meniu = W.QMenu(parinte)
    meniu.setWindowFlags(meniu.windowFlags() | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.NoDropShadowWindowHint)
    meniu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    return meniu


# ------------------------------------------------------------------ suprafețe


class Fundal(W.QWidget):
    """Fundalul ferestrei: pete de culoare vii, foarte difuze, desenate o dată pe dimensiune."""

    PETE = (  # (x, y, rază relativă, culoare)
        (0.00, 0.00, 0.60, "#9fe8b8"),   # mentă
        (0.58, -0.12, 0.55, "#aed6ff"),  # cer
        (1.04, 0.48, 0.55, "#d4c4ff"),   # lavandă
        (0.28, 1.06, 0.60, "#ffd3ad"),   # piersică
        (0.80, 1.04, 0.45, "#a9eedd"),   # acvamarin
    )

    def __init__(self):
        super().__init__()
        self._cache: QtGui.QPixmap | None = None
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)

    def resizeEvent(self, event):
        self._cache = None
        super().resizeEvent(event)

    def _deseneaza(self) -> QtGui.QPixmap:
        dpr = self.devicePixelRatioF()
        pm = QtGui.QPixmap(int(self.width() * dpr), int(self.height() * dpr))
        pm.setDevicePixelRatio(dpr)
        p = QtGui.QPainter(pm)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        baza = QtGui.QLinearGradient(0, 0, w, h)
        baza.setColorAt(0, QtGui.QColor("#f2f8f4"))
        baza.setColorAt(1, QtGui.QColor("#eef0f8"))
        p.fillRect(self.rect(), baza)
        for x, y, raza, culoare in self.PETE:
            c = QtGui.QColor(culoare)
            g = QtGui.QRadialGradient(QtCore.QPointF(x * w, y * h), raza * max(w, h))
            for pozitie, alfa in ((0, 235), (0.4, 120), (0.75, 30), (1, 0)):
                c.setAlpha(alfa)
                g.setColorAt(pozitie, c)
            p.fillRect(self.rect(), g)
        p.end()
        return pm

    def paintEvent(self, event):
        if self._cache is None:
            self._cache = self._deseneaza()
        QtGui.QPainter(self).drawPixmap(0, 0, self._cache)


def _animatie(parinte: QtCore.QObject, durata: int, la_schimbare, curba=QtCore.QEasingCurve.Type.OutCubic):
    anim = QtCore.QVariantAnimation(parinte)
    anim.setDuration(durata)
    anim.setEasingCurve(curba)
    anim.valueChanged.connect(la_schimbare)
    return anim


def _porneste(anim: QtCore.QVariantAnimation, de_la: float, pana_la: float):
    anim.stop()
    anim.setStartValue(float(de_la))
    anim.setEndValue(float(pana_la))
    anim.start()


class UmbraRapida(W.QGraphicsEffect):
    """Umbră moale sub o formă rotunjită, precalculată o singură dată pentru fiecare dimensiune.

    `QGraphicsDropShadowEffect` refăcea blur-ul la fiecare cadru (~90 ms pe ecran 175 %), ceea ce
    făcea animațiile sacadate. Aici umbra e doar o imagine pusă sub widget, iar widget-ul se desenează normal.
    """

    def __init__(self, parinte: W.QWidget, raza_colt: float, culoare: str | QtGui.QColor = QtGui.QColor(28, 52, 40),
                 blur: float = 34, dy: float = 10, alfa: int = 30):
        super().__init__(parinte)
        self.raza_colt = raza_colt
        self.culoare = QtGui.QColor(culoare)
        self.blur, self.dy, self.alfa = blur, dy, alfa
        self._cache: tuple[tuple, QtGui.QPixmap] | None = None

    def seteaza(self, blur: float, dy: float, alfa: int):
        self.blur, self.dy, self.alfa = blur, dy, alfa
        self.updateBoundingRect()
        self.update()

    def boundingRectFor(self, rect: QtCore.QRectF) -> QtCore.QRectF:
        b = self.blur
        return rect.adjusted(-b, -b + min(0, self.dy), b, b + max(0, self.dy))

    def _umbra(self, marime: QtCore.QSizeF, dpr: float) -> QtGui.QPixmap:
        b = int(self.blur)
        cheie = (round(marime.width()), round(marime.height()), b, self.alfa, self.culoare.rgb(), dpr)
        if self._cache and self._cache[0] == cheie:
            return self._cache[1]
        latime, inaltime = marime.width() + 2 * b, marime.height() + 2 * b
        pm = QtGui.QPixmap(max(1, int(latime * dpr)), max(1, int(inaltime * dpr)))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QtGui.QPainter(pm)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        straturi = 16  # forme concentrice tot mai mari și mai transparente ≈ blur gaussian
        for i in range(straturi):
            t = i / (straturi - 1)
            extindere = b * (1 - t) * 0.95
            c = QtGui.QColor(self.culoare)
            c.setAlphaF(min(1.0, self.alfa / 255 * 2.2 / straturi * (0.35 + t)))
            p.setBrush(c)
            r = QtCore.QRectF(b - extindere, b - extindere, marime.width() + 2 * extindere,
                              marime.height() + 2 * extindere)
            raza = self.raza_colt + extindere
            p.drawRoundedRect(r, raza, raza)
        p.end()
        self._cache = (cheie, pm)
        return pm

    def draw(self, painter: QtGui.QPainter):
        if self.alfa > 0:
            sursa = self.sourceBoundingRect(Qt.CoordinateSystem.LogicalCoordinates)
            pm = self._umbra(sursa.size(), painter.device().devicePixelRatioF() if painter.device() else 1.0)
            painter.drawPixmap(QtCore.QPointF(sursa.left() - int(self.blur), sursa.top() - int(self.blur) + self.dy), pm)
        self.drawSource(painter)


class Sticla(W.QFrame):
    """Suprafață „liquid glass”: translucidă, mai luminoasă sus, cu muchie luminoasă și contur fin.

    `nuanta` colorează discret sticla (se schimbă animat), `interactiv=True` o „ridică” la hover.
    `umbra=False` pentru suprafețele care conțin un QWebEngineView: efectele grafice îl lasă gol.
    """

    def __init__(self, raza: float = 22, opacitate: float = 0.6, umbra: bool = True, nuanta: str | None = None,
                 interactiv: bool = False, contur_nuanta: bool = True):
        super().__init__()
        self.raza, self.opacitate, self.contur_nuanta = raza, opacitate, contur_nuanta
        self._nuanta = QtGui.QColor(nuanta) if nuanta else None
        self._forta_nuanta = 1.0 if nuanta else 0.0
        self._ridicare = 0.0
        self.setObjectName("sticla")
        self._efect = None
        if umbra:
            self._efect = UmbraRapida(self, raza)
            self.setGraphicsEffect(self._efect)
            self._aplica_umbra()
        self._anim_nuanta = _animatie(self, 340, self._la_nuanta)
        self._anim_ridicare = _animatie(self, 220, self._la_ridicare) if interactiv else None

    @property
    def nuanta(self):
        return self._nuanta if self._forta_nuanta > 0 else None

    def _aplica_umbra(self):
        if self._efect:
            r = self._ridicare
            self._efect.seteaza(blur=22 + 8 * r, dy=8 + 4 * r, alfa=int(36 + 24 * r))

    def _la_nuanta(self, valoare):
        self._forta_nuanta = valoare
        self.update()

    def _la_ridicare(self, valoare):
        self._ridicare = valoare
        self._aplica_umbra()
        self.update()

    def seteaza_nuanta(self, nuanta: str | None, animat: bool = True):
        if nuanta:
            self._nuanta = QtGui.QColor(nuanta)
        tinta = 1.0 if nuanta else 0.0
        if animat and self.isVisible():
            _porneste(self._anim_nuanta, self._forta_nuanta, tinta)
        else:
            self._la_nuanta(tinta)

    def enterEvent(self, event):
        if self._anim_ridicare:
            _porneste(self._anim_ridicare, self._ridicare, 1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._anim_ridicare:
            _porneste(self._anim_ridicare, self._ridicare, 0.0)
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        cale = QtGui.QPainterPath()
        cale.addRoundedRect(r, self.raza, self.raza)

        a = self.opacitate + 0.08 * self._ridicare
        corp = QtGui.QLinearGradient(0, r.top(), 0, r.bottom())
        corp.setColorAt(0, QtGui.QColor(255, 255, 255, int(255 * min(1.0, a + 0.18))))
        corp.setColorAt(1, QtGui.QColor(255, 255, 255, int(255 * max(0.0, a - 0.08))))
        p.fillPath(cale, corp)
        forta = self._forta_nuanta
        if self._nuanta is not None and forta > 0:
            n = QtGui.QColor(self._nuanta)
            nuanta = QtGui.QLinearGradient(0, r.top(), r.width(), r.bottom())
            n.setAlpha(int(58 * forta))
            nuanta.setColorAt(0, n)
            n.setAlpha(int(22 * forta))
            nuanta.setColorAt(1, n)
            p.fillPath(cale, nuanta)

        # reflexia difuză din partea de sus („luciul” sticlei)
        luciu = QtGui.QLinearGradient(0, r.top(), 0, r.top() + min(r.height() * 0.55, 120))
        luciu.setColorAt(0, QtGui.QColor(255, 255, 255, 130))
        luciu.setColorAt(1, QtGui.QColor(255, 255, 255, 0))
        p.fillPath(cale, luciu)

        # contur exterior fin, ca sticla să se despartă de fundal
        p.setPen(QtGui.QPen(QtGui.QColor(18, 40, 28, 24), 1))
        p.drawPath(cale)
        # muchia luminoasă interioară: puternică sus, discretă la mijloc, revine jos
        interior = r.adjusted(1, 1, -1, -1)
        cale_int = QtGui.QPainterPath()
        cale_int.addRoundedRect(interior, max(0.0, self.raza - 1), max(0.0, self.raza - 1))
        muchie = QtGui.QLinearGradient(0, interior.top(), 0, interior.bottom())
        muchie.setColorAt(0, QtGui.QColor(255, 255, 255, 255))
        muchie.setColorAt(0.35, QtGui.QColor(255, 255, 255, 90))
        muchie.setColorAt(1, QtGui.QColor(255, 255, 255, 180))
        p.setPen(QtGui.QPen(QtGui.QBrush(muchie), 1.3))
        p.drawPath(cale_int)
        if self._nuanta is not None and forta > 0 and self.contur_nuanta:
            n = QtGui.QColor(self._nuanta)
            n.setAlpha(int(130 * forta))
            p.setPen(QtGui.QPen(n, 1.4))
            p.drawPath(cale)


def card(margini=(18, 16, 18, 16), spatiu: int = 12, umbra: bool = True, raza: float = 22,
         opacitate: float = 0.6, interactiv: bool = False) -> tuple[Sticla, W.QVBoxLayout]:
    frame = Sticla(raza, opacitate, umbra, interactiv=interactiv)
    layout = W.QVBoxLayout(frame)
    layout.setContentsMargins(*margini)
    layout.setSpacing(spatiu)
    return frame, layout


def titlu_card(text: str, simbol: str | None = None, detaliu: str = "") -> W.QHBoxLayout:
    row = W.QHBoxLayout()
    row.setSpacing(8)
    if simbol:
        row.addWidget(imagine_icoana(simbol, ACCENT, 18))
    row.addWidget(text_label(text, "titluCard"))
    if detaliu:
        row.addWidget(text_label(detaliu, "detaliuCard"))
    row.addStretch()
    return row


class Notificare(W.QWidget):
    """Mesaj scurt, în stil HUD, care apare jos pe centru și dispare singur (înlocuiește bara de stare)."""

    def __init__(self, parinte: W.QWidget):
        super().__init__(parinte)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.text = ""
        self._opacitate = W.QGraphicsOpacityEffect(self)
        self._opacitate.setOpacity(0.0)
        self.setGraphicsEffect(self._opacitate)
        self._anim = QtCore.QPropertyAnimation(self._opacitate, b"opacity", self)
        self._anim.setDuration(260)
        self._anim.setEasingCurve(QtCore.QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(lambda _: self._pozitioneaza())
        self._anim.finished.connect(self._dupa_animatie)
        self._timer = QtCore.QTimer(self, singleShot=True, timeout=self.clearMessage)
        parinte.installEventFilter(self)
        self.hide()

    def eventFilter(self, obiect, eveniment):
        if eveniment.type() == QtCore.QEvent.Type.Resize:
            self._pozitioneaza()
        return False

    def _font(self) -> QtGui.QFont:
        return font_ui(13, QtGui.QFont.Weight.DemiBold)

    def _pozitioneaza(self):
        fm = QtGui.QFontMetrics(self._font())
        latime = min(fm.horizontalAdvance(self.text) + 44, self.parentWidget().width() - 40)
        self.resize(latime, 38)
        alunecare = int(16 * (1 - self._opacitate.opacity()))  # urcă ușor când apare, coboară când dispare
        self.move((self.parentWidget().width() - latime) // 2, self.parentWidget().height() - 38 - 22 + alunecare)

    def showMessage(self, text: str, ms: int = 0):
        self.text = text
        self._pozitioneaza()
        self.show()
        self.raise_()
        self.update()
        self._anim.stop()
        self._anim.setStartValue(self._opacitate.opacity())
        self._anim.setEndValue(1.0)
        self._anim.start()
        if ms:
            self._timer.start(ms)
        else:
            self._timer.stop()

    def clearMessage(self):
        self._anim.stop()
        self._anim.setStartValue(self._opacitate.opacity())
        self._anim.setEndValue(0.0)
        self._anim.start()

    def _dupa_animatie(self):
        if self._opacitate.opacity() < 0.01:
            self.hide()

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 60), 1))
        p.setBrush(QtGui.QColor(28, 30, 32, 226))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.setFont(self._font())
        p.setPen(QtGui.QColor("#ffffff"))
        p.drawText(r.adjusted(18, 0, -18, 0), Qt.AlignmentFlag.AlignCenter,
                   p.fontMetrics().elidedText(self.text, Qt.TextElideMode.ElideRight, int(r.width() - 36)))


# ------------------------------------------------------------------ controale


class Pastila(W.QWidget):
    """Etichetă-capsulă (stare, zonă). Textul e închis la culoare automat până trece de 4,5:1."""

    def __init__(self, text: str = "", culoare: str = ACCENT_VIU, punct: bool = False):
        super().__init__()
        self.setSizePolicy(W.QSizePolicy.Policy.Fixed, W.QSizePolicy.Policy.Fixed)
        self.seteaza(text, culoare, punct)

    def _font(self) -> QtGui.QFont:
        return font_ui(12, QtGui.QFont.Weight.DemiBold)

    def seteaza(self, text: str, culoare: str, punct: bool = False):
        self.text, self.punct = text, punct
        self.culoare = QtGui.QColor(culoare)
        self.fundal = amesteca(culoare, "#ffffff", 0.15)
        self.culoare_text = culoare_lizibila(culoare, self.fundal)
        self.setAccessibleName(text)
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QtCore.QSize:
        latime = QtGui.QFontMetrics(self._font()).horizontalAdvance(self.text) + 22 + (12 if self.punct else 0)
        return QtCore.QSize(latime, 24)

    def minimumSizeHint(self) -> QtCore.QSize:
        return self.sizeHint()

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        r.setHeight(min(r.height(), 24))
        r.moveCenter(QtCore.QPointF(r.center().x(), self.height() / 2))
        margine = QtGui.QColor(self.culoare)
        margine.setAlpha(70)
        p.setPen(QtGui.QPen(margine, 1))
        p.setBrush(self.fundal)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        x = r.left() + 11
        if self.punct:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(self.culoare)
            p.drawEllipse(QtCore.QPointF(x + 3.5, r.center().y()), 3.5, 3.5)
            x += 12
        p.setFont(self._font())
        p.setPen(self.culoare_text)
        p.drawText(QtCore.QRectF(x, r.top(), r.right() - x - 8, r.height()),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text)


class Cip(W.QWidget):
    """Capsulă de sticlă cu iconiță și text (vremea din bara de sus)."""

    def __init__(self, text: str = "", simbol: str = "vreme", culoare: str = ICON):
        super().__init__()
        self.setSizePolicy(W.QSizePolicy.Policy.Fixed, W.QSizePolicy.Policy.Fixed)
        self.seteaza(text, simbol, culoare)

    def _font(self):
        return font_ui(13, QtGui.QFont.Weight.DemiBold)

    def seteaza(self, text: str, simbol: str, culoare: str):
        self.text, self.simbol, self.culoare = text, simbol, culoare
        self.setAccessibleName(text)
        self.updateGeometry()
        self.update()

    def sizeHint(self):
        return QtCore.QSize(QtGui.QFontMetrics(self._font()).horizontalAdvance(self.text) + 50, 34)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QtGui.QPen(QtGui.QColor(18, 40, 28, 28), 1))
        p.setBrush(QtGui.QColor(255, 255, 255, 190))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.drawPixmap(QtCore.QRectF(r.left() + 12, r.center().y() - 9, 18, 18).toRect(),
                     icoana(self.simbol, self.culoare, 18).pixmap(QtCore.QSize(18, 18), 2.0))
        p.setFont(self._font())
        p.setPen(QtGui.QColor(TEXT))
        p.drawText(r.adjusted(36, 0, -12, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text)


class StareModul(W.QWidget):
    """Rând din bara laterală: punct colorat, numele modulului și starea lui."""

    def __init__(self, nume: str):
        super().__init__()
        row = W.QHBoxLayout(self)
        row.setContentsMargins(10, 3, 6, 3)
        row.setSpacing(8)
        self.punct = W.QLabel()
        self.punct.setFixedSize(8, 8)
        row.addWidget(self.punct)
        row.addWidget(text_label(nume, "mic"))
        row.addStretch()
        self.stare = text_label("", "stareModul")
        row.addWidget(self.stare)

    def seteaza(self, text: str, culoare: str):
        self.punct.setStyleSheet(f"background: {culoare}; border-radius: 4px;")
        self.stare.setText(text)
        self.stare.setStyleSheet(f"color: {culoare_lizibila(culoare, '#f4f6f5').name()};")
        self.setToolTip(text)


class Stepper(W.QWidget):
    """Selector numeric în stil iOS: − valoare +. Răspunde și la săgețile de pe tastatură."""

    valueChanged = Signal(int)

    def __init__(self, eticheta: str):
        super().__init__()
        self._min, self._max, self._valoare = 1, 9, 1
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(eticheta)
        row = W.QHBoxLayout(self)
        row.setContentsMargins(14, 3, 4, 3)
        row.setSpacing(4)
        row.addWidget(text_label(eticheta, "etichetaStepper"))
        row.addSpacing(6)
        self.minus = buton("", "minus", "rotund")
        self.plus = buton("", "plus", "rotund")
        self.eticheta = text_label("1", "valoareStepper")
        self.eticheta.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.eticheta.setFixedWidth(22)
        for b in (self.minus, self.plus):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.minus.clicked.connect(lambda: self.setValue(self._valoare - 1))
        self.plus.clicked.connect(lambda: self.setValue(self._valoare + 1))
        row.addWidget(self.minus)
        row.addWidget(self.eticheta)
        row.addWidget(self.plus)
        self.setFixedHeight(38)

    def setRange(self, minim: int, maxim: int):
        self._min, self._max = minim, maxim
        self.setValue(self._valoare)

    def setValue(self, valoare: int):
        valoare = max(self._min, min(self._max, valoare))
        schimbat = valoare != self._valoare
        self._valoare = valoare
        self.eticheta.setText(str(valoare))
        self.minus.setEnabled(valoare > self._min)
        self.plus.setEnabled(valoare < self._max)
        if schimbat:
            self.valueChanged.emit(valoare)

    def value(self) -> int:
        return self._valoare

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Right, Qt.Key.Key_Plus):
            self.setValue(self._valoare + 1)
        elif event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Left, Qt.Key.Key_Minus):
            self.setValue(self._valoare - 1)
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QtGui.QPen(QtGui.QColor(ACCENT) if self.hasFocus() else QtGui.QColor(18, 40, 28, 30),
                            1.6 if self.hasFocus() else 1))
        p.setBrush(QtGui.QColor(255, 255, 255, 200))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)


class Indicator(W.QWidget):
    """Etichetă mică cu iconiță, valoare mare dedesubt și, opțional, o notă."""

    def __init__(self, simbol: str, eticheta: str, valoare: str = "—", rol_valoare: str = "valoare"):
        super().__init__()
        col = W.QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(2)
        sus = W.QHBoxLayout()
        sus.setSpacing(6)
        sus.addWidget(imagine_icoana(simbol, ACCENT, 15))
        self.eticheta = text_label(eticheta, "etichetaIndicator")
        sus.addWidget(self.eticheta)
        sus.addStretch()
        col.addLayout(sus)
        self.valoare = text_label(valoare, rol_valoare)
        col.addWidget(self.valoare)
        self.nota = text_label("", "notaIndicator")
        self.nota.hide()
        col.addWidget(self.nota)

    def seteaza(self, valoare: str, nota: str | None = None):
        animeaza_valoare(self.valoare, valoare)
        if nota is not None:
            self.nota.setText(nota)
            self.nota.setVisible(bool(nota))

    def seteaza_eticheta(self, text: str):
        self.eticheta.setText(text)


class Kpi(Sticla):
    """Plăcuță de sticlă cu o cifră importantă (comenzi, zone, distanță, durată)."""

    def __init__(self, simbol: str, eticheta: str, culori: tuple[str, str] = ("#3ddc6e", "#1f9d48")):
        super().__init__(raza=20, opacitate=0.58, interactiv=True)
        row = W.QHBoxLayout(self)
        row.setContentsMargins(16, 10, 16, 10)
        row.setSpacing(12)
        bula = W.QLabel()
        bula.setFixedSize(40, 40)
        bula.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bula.setStyleSheet(f"background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {culori[0]}, "
                           f"stop:1 {culori[1]}); border-radius: 20px; border: 1px solid rgba(255,255,255,0.6);")
        bula.setPixmap(icoana(simbol, "#ffffff", 20, 2.0).pixmap(QtCore.QSize(20, 20), 2.0))
        bula.setGraphicsEffect(UmbraRapida(bula, 20, culori[1], blur=10, dy=4, alfa=120))
        row.addWidget(bula, 0, Qt.AlignmentFlag.AlignVCenter)
        col = W.QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(text_label(eticheta, "etichetaKpi"))
        self.valoare = text_label("—", "valoareKpi")
        col.addWidget(self.valoare)
        self.nota = text_label("", "notaIndicator")
        col.addWidget(self.nota)
        row.addLayout(col, 1)

    def seteaza(self, valoare: str, nota: str = ""):
        animeaza_valoare(self.valoare, valoare)
        self.nota.setText(nota)


_NUMAR = re.compile(r"([+]?)(\d+(?:,\d+)?)(\D*)")


def animeaza_valoare(label: W.QLabel, text: str, durata: int = 700):
    """Cifrele „urcă” până la valoarea nouă (ex. 0 → 10,5 km). Textele fără un singur număr se schimbă direct."""
    anterior = getattr(label, "_anim_valoare", None)
    if anterior is not None:
        anterior.stop()
    potrivire = _NUMAR.fullmatch(text)
    vechi = _NUMAR.fullmatch(label.text())
    if not potrivire or not label.isVisible():
        label.setText(text)
        return
    prefix, numar, sufix = potrivire.groups()
    zecimale = len(numar.split(",")[1]) if "," in numar else 0
    tinta = float(numar.replace(",", "."))
    start = float(vechi.group(2).replace(",", ".")) if vechi else 0.0
    if start == tinta:
        label.setText(text)
        return

    def scrie(v):
        label.setText(f"{prefix}{float(v):.{zecimale}f}".replace(".", ",") + sufix)

    anim = _animatie(label, durata, scrie)
    anim.finished.connect(lambda: label.setText(text))
    label._anim_valoare = anim
    _porneste(anim, start, tinta)


class ProfilAltitudine(W.QWidget):
    """Grafic de tip arie pentru profilul de altitudine al rutei."""

    def __init__(self, culoare: str = ACCENT_VIU, inaltime: int = 64):
        super().__init__()
        self.setMinimumHeight(inaltime)
        self.culoare = QtGui.QColor(culoare)
        self.valori: tuple[float, ...] = ()
        self._progres = 1.0
        self._anim = _animatie(self, 900, self._la_progres)

    def _la_progres(self, valoare):
        self._progres = valoare
        self.update()

    def seteaza(self, valori, culoare: str | None = None):
        valori = tuple(valori)
        schimbat = valori != self.valori
        self.valori = valori
        if culoare:
            self.culoare = QtGui.QColor(culoare)
        if schimbat and len(valori) >= 2 and self.isVisible():
            _porneste(self._anim, 0.0, 1.0)  # linia se desenează de la stânga la dreapta
        self.update()

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(2, 6, -2, -14)
        p.setFont(font_ui(11))
        if len(self.valori) < 2:
            p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0, 30), 1.2, Qt.PenStyle.DashLine))
            p.drawLine(QtCore.QPointF(r.left(), r.bottom()), QtCore.QPointF(r.right(), r.bottom()))
            p.setPen(QtGui.QColor(TEXT_2))
            p.drawText(QtCore.QRectF(self.rect()), Qt.AlignmentFlag.AlignCenter, "Profilul apare după generarea rutei")
            return
        lo, hi = min(self.valori), max(self.valori)
        span = max(hi - lo, 1.0)
        n = len(self.valori) - 1
        puncte = [QtCore.QPointF(r.left() + r.width() * i / n, r.bottom() - (v - lo) / span * r.height() * 0.92)
                  for i, v in enumerate(self.valori)]
        linie = QtGui.QPainterPath(puncte[0])
        for a, b in zip(puncte, puncte[1:]):  # curbă netedă prin punctele de mijloc
            mijloc = (a + b) / 2
            linie.quadTo(a, mijloc)
        linie.lineTo(puncte[-1])
        arie = QtGui.QPainterPath(linie)
        arie.lineTo(r.right(), r.bottom())
        arie.lineTo(r.left(), r.bottom())
        arie.closeSubpath()
        grad = QtGui.QLinearGradient(0, r.top(), 0, r.bottom())
        sus, jos = QtGui.QColor(self.culoare), QtGui.QColor(self.culoare)
        sus.setAlpha(90)
        jos.setAlpha(0)
        grad.setColorAt(0, sus)
        grad.setColorAt(1, jos)
        p.save()
        p.setClipRect(QtCore.QRectF(0, 0, r.left() + r.width() * self._progres + 2, self.height()))
        p.fillPath(arie, grad)
        p.setPen(QtGui.QPen(culoare_lizibila(self.culoare, "#ffffff", 3.0), 2.2, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(linie)
        p.restore()
        if self._progres < 1:  # „capul” liniei, un punct luminos care parcurge profilul
            i = min(len(puncte) - 1, int(self._progres * n))
            p.setPen(QtGui.QPen(QtGui.QColor("white"), 2))
            p.setBrush(self.culoare)
            p.drawEllipse(puncte[i], 4, 4)
        p.setPen(QtGui.QColor(TEXT_2))
        p.drawText(QtCore.QRectF(r.left(), r.bottom() + 1, r.width(), 13), Qt.AlignmentFlag.AlignLeft,
                   f"{lo:.0f} m")
        p.drawText(QtCore.QRectF(r.left(), r.bottom() + 1, r.width(), 13), Qt.AlignmentFlag.AlignRight,
                   f"max {hi:.0f} m")


# ------------------------------------------------------------------ tabel


class RandGrup:
    """Rând-titlu întins pe toată lățimea tabelului (ex. „Zona A · 7 comenzi”)."""

    def __init__(self, text: str, culoare: str, detaliu: str = ""):
        self.text, self.culoare, self.detaliu = text, culoare, detaliu


PADDING_CELULA = 10  # trebuie să fie egal cu padding-ul din `QTableWidget::item` (stil.qss)


class Tabel(W.QTableWidget):
    """Tabel cu rânduri-titlu opționale și mesaj afișat peste el când nu are rânduri."""

    def __init__(self, coloane: list[str], mesaj_gol: str, extinsa: int | None = None):
        """`extinsa` = coloana care ocupă spațiul rămas; celelalte se potrivesc conținutului."""
        super().__init__(0, len(coloane))
        self.setHorizontalHeaderLabels(coloane)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(42)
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
        self.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)  # se poate parcurge cu tastatura
        self.setMouseTracking(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setFrameShape(W.QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.mesaj_gol = mesaj_gol

    def umple(self, randuri: list, mesaj_gol: str | None = None):
        """Fiecare rând e o listă de celule (text sau QWidget, ex. o Pastila) sau un `RandGrup`."""
        if mesaj_gol is not None:
            self.mesaj_gol = mesaj_gol
        self.clearContents()
        self.clearSpans()
        self.setRowCount(len(randuri))
        antet = self.horizontalHeader()
        latimi = [antet.sectionSizeFromContents(j).width() + 12 for j in range(self.columnCount())]
        fm = self.fontMetrics()
        for i, rand in enumerate(randuri):
            if isinstance(rand, RandGrup):
                self._rand_grup(i, rand)
                continue
            self.setRowHeight(i, 42)
            for j, valoare in enumerate(rand):
                if isinstance(valoare, W.QWidget):
                    gazda = W.QWidget()
                    l = W.QHBoxLayout(gazda)
                    l.setContentsMargins(0, 0, 0, 0)  # celula are deja padding 10 px din stil.qss
                    l.addWidget(valoare, 0, Qt.AlignmentFlag.AlignVCenter)
                    l.addStretch()
                    self.setCellWidget(i, j, gazda)
                    item = W.QTableWidgetItem()
                    item.setData(Qt.ItemDataRole.AccessibleTextRole, valoare.accessibleName())
                    self.setItem(i, j, item)
                    # Qt nu ține cont de widget-urile din celule, așa că le măsurăm noi (cu tot cu margini).
                    latimi[j] = max(latimi[j], max(valoare.sizeHint().width(), valoare.minimumWidth()) + 2 * PADDING_CELULA + 6)
                else:
                    self.setItem(i, j, W.QTableWidgetItem(str(valoare)))
                    latimi[j] = max(latimi[j], fm.horizontalAdvance(str(valoare)) + 2 * PADDING_CELULA + 10)
        if self.extinsa is not None:
            for j, latime in enumerate(latimi):
                if j != self.extinsa:
                    self.setColumnWidth(j, latime)
        self.viewport().update()

    def _rand_grup(self, i: int, grup: RandGrup):
        self.setSpan(i, 0, 1, self.columnCount())
        self.setRowHeight(i, 38)
        gazda = W.QWidget()
        gazda.setObjectName("randGrup")
        l = W.QHBoxLayout(gazda)
        l.setContentsMargins(10, 8, 10, 2)
        l.setSpacing(8)
        punct = W.QLabel()
        punct.setFixedSize(10, 10)
        punct.setStyleSheet(f"background: {grup.culoare}; border-radius: 5px;")
        l.addWidget(punct)
        l.addWidget(text_label(grup.text, "titluGrup"))
        if grup.detaliu:
            l.addWidget(text_label(grup.detaliu, "mic"))
        l.addStretch()
        item = W.QTableWidgetItem(grup.text)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled)
        item.setForeground(QtGui.QBrush(Qt.GlobalColor.transparent))
        self.setItem(i, 0, item)
        self.setCellWidget(i, 0, gazda)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.rowCount() == 0:
            p = QtGui.QPainter(self.viewport())
            p.setPen(QtGui.QColor(TEXT_2))
            p.drawText(self.viewport().rect().adjusted(16, 8, -16, -8),
                       Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.mesaj_gol)


# ------------------------------------------------------------------ liste


class ElementZona(W.QWidget):
    """Rând clicabil (și accesibil din tastatură) din lista de zone."""

    apasat = Signal(str)

    def __init__(self, id_zona: str, culoare: str, detalii: str, durata: str):
        super().__init__()
        self.id_zona = id_zona
        self.culoare = QtGui.QColor(culoare)
        self.activ = False
        self._hover = 0.0
        self._activ = 0.0
        self._apasat = 0.0
        self._anim_hover = _animatie(self, 180, lambda v: self._seteaza("_hover", v))
        self._anim_activ = _animatie(self, 320, lambda v: self._seteaza("_activ", v))
        self._anim_apasat = _animatie(self, 420, lambda v: self._seteaza("_apasat", v),
                                      QtCore.QEasingCurve.Type.OutBack)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(f"Zona {id_zona}, {detalii}, {durata}")
        self.setToolTip("Clic pentru a evidenția zona pe hartă")
        row = W.QHBoxLayout(self)
        row.setContentsMargins(36, 7, 14, 7)  # în stânga stă punctul colorat, desenat în paintEvent
        row.setSpacing(12)
        col = W.QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(text_label(f"Zona {id_zona}", "numeZona"))
        col.addWidget(text_label(detalii, "mic"))
        row.addLayout(col, 1)
        row.addWidget(text_label(durata, "durataZona"))
        self.setMinimumHeight(50)

    def _seteaza(self, nume, valoare):
        setattr(self, nume, valoare)
        self.update()

    def seteaza_activ(self, activ: bool):
        self.activ = activ
        _porneste(self._anim_activ, self._activ, 1.0 if activ else 0.0)

    def enterEvent(self, event):
        _porneste(self._anim_hover, self._hover, 1.0)

    def leaveEvent(self, event):
        _porneste(self._anim_hover, self._hover, 0.0)

    def mousePressEvent(self, event):
        self._anim_apasat.stop()
        self._seteaza("_apasat", 1.0)

    def mouseReleaseEvent(self, event):
        _porneste(self._anim_apasat, 1.0, 0.0)  # revine cu un mic „arc”, ca un buton fizic
        self.apasat.emit(self.id_zona)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.apasat.emit(self.id_zona)
        else:
            super().keyPressEvent(event)

    def focusInEvent(self, event):
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self.update()
        super().focusOutEvent(event)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1)
        strangere = 2.5 * self._apasat
        r = r.adjusted(strangere, strangere * 0.6, -strangere, -strangere * 0.6)
        a = self._activ
        baza = QtGui.QColor(255, 255, 255, int(140 + 75 * self._hover))
        nuanta = amesteca(self.culoare, "#ffffff", 0.2)
        fundal = QtGui.QColor(
            int(baza.red() + (nuanta.red() - baza.red()) * a), int(baza.green() + (nuanta.green() - baza.green()) * a),
            int(baza.blue() + (nuanta.blue() - baza.blue()) * a), int(baza.alpha() + (235 - baza.alpha()) * a))
        margine = QtGui.QColor(self.culoare)
        margine.setAlpha(int(22 + 140 * a))
        if a < 0.5:
            margine = QtGui.QColor(18, 40, 28, int(22 + 40 * a))
        if a > 0.01:  # strălucire în culoarea zonei
            halo = QtGui.QColor(self.culoare)
            halo.setAlpha(int(40 * a))
            p.setPen(QtGui.QPen(halo, 4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(-1, -1, 1, 1), 15, 15)
        p.setBrush(fundal)
        p.setPen(QtGui.QPen(margine, 1.2))
        p.drawRoundedRect(r, 14, 14)
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QtGui.QPen(QtGui.QColor(ACCENT), 2))
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 13, 13)
        p.setPen(QtGui.QPen(QtGui.QColor("white"), 2))
        p.setBrush(self.culoare)
        raza = 6.5 + 1.5 * self._activ
        p.drawEllipse(QtCore.QPointF(r.left() + 19, r.center().y()), raza, raza)


class IndicatorSelectie(W.QWidget):
    """Capsula de sub butonul activ din navigare. Alunecă la butonul nou cu un mic „arc” (spring)."""

    def __init__(self, parinte: W.QWidget):
        super().__init__(parinte)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._anim = QtCore.QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(420)
        curba = QtCore.QEasingCurve(QtCore.QEasingCurve.Type.OutBack)
        curba.setOvershoot(0.9)
        self._anim.setEasingCurve(curba)
        self.lower()

    def muta_la(self, tinta: QtCore.QRect, animat: bool = True):
        self._anim.stop()
        if animat and self.isVisible() and not self.geometry().isEmpty():
            self._anim.setStartValue(self.geometry())
            self._anim.setEndValue(tinta)
            self._anim.start()
        else:
            self.setGeometry(tinta)
        self.show()
        self.lower()

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1)
        fundal = QtGui.QLinearGradient(0, r.top(), r.width(), r.bottom())
        fundal.setColorAt(0, QtGui.QColor(52, 199, 89, 118))
        fundal.setColorAt(1, QtGui.QColor(48, 176, 199, 78))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fundal)
        p.drawRoundedRect(r, 12, 12)
        luciu = QtGui.QLinearGradient(0, r.top(), 0, r.bottom())
        luciu.setColorAt(0, QtGui.QColor(255, 255, 255, 150))
        luciu.setColorAt(0.5, QtGui.QColor(255, 255, 255, 0))
        p.setBrush(luciu)
        p.drawRoundedRect(r, 12, 12)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 210), 1))
        p.drawRoundedRect(r, 12, 12)


class _StratTranzitie(W.QWidget):
    """Strat opac peste stiva de pagini cât durează tranziția: fundal + pagina veche + pagina nouă."""

    def __init__(self, parinte, fundal: QtGui.QPixmap | None, vechi: QtGui.QPixmap, nou: QtGui.QPixmap | None,
                 directie: int):
        super().__init__(parinte)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)   # dedesubt nu se mai redesenează nimic
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.fundal, self.vechi, self.nou, self.directie = fundal, vechi, nou, directie
        self.t = 0.0

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
        if self.fundal is not None:
            p.drawPixmap(0, 0, self.fundal)
        else:
            p.fillRect(self.rect(), self.palette().window())
        t = self.t
        iesire = min(1.0, t / 0.45)                      # pagina veche: se estompează și urcă puțin
        p.setOpacity(1 - iesire)
        p.drawPixmap(QtCore.QPointF(0, -16 * self.directie * iesire), self.vechi)
        if self.nou is None:
            return
        intrare = max(0.0, (t - 0.25) / 0.75)            # pagina nouă: apare de jos, cu încetinire la final
        usurare = 1 - (1 - intrare) ** 3
        p.setOpacity(usurare)
        p.drawPixmap(QtCore.QPointF(0, 24 * self.directie * (1 - usurare)), self.nou)


class PaginiAnimate(W.QStackedWidget):
    """Stivă de pagini cu tranziție: pagina veche se estompează, cea nouă intră alunecând.

    Animația rulează pe imagini ale paginilor, într-un strat opac, deci costă doar câteva desene de imagine
    pe cadru, oricât de complicate ar fi paginile.
    """

    DURATA = 420

    def _fundal_sub(self) -> QtGui.QPixmap | None:
        radacina = self.window().centralWidget()
        cache = getattr(radacina, "_cache", None)
        if not isinstance(cache, QtGui.QPixmap):
            return None
        dpr = cache.devicePixelRatio()
        pozitie = self.mapTo(radacina, QtCore.QPoint(0, 0))
        bucata = cache.copy(QtCore.QRect(int(pozitie.x() * dpr), int(pozitie.y() * dpr),
                                         int(self.width() * dpr), int(self.height() * dpr)))
        bucata.setDevicePixelRatio(dpr)
        return bucata

    def _imagine_zona(self) -> QtGui.QPixmap:
        """Ce se vede acum în zona paginilor, cu tot cu fundal și umbrele cardurilor vecine."""
        fereastra = self.window()
        return fereastra.grab(QtCore.QRect(self.mapTo(fereastra, QtCore.QPoint(0, 0)), self.size()))

    def setCurrentIndex(self, index: int):
        vechi = self.currentIndex()
        if index == vechi or not self.isVisible() or vechi < 0:
            super().setCurrentIndex(index)
            return
        directie = 1 if index > vechi else -1
        instantaneu_vechi = self._imagine_zona()
        super().setCurrentIndex(index)
        strat = _StratTranzitie(self, self._fundal_sub(), instantaneu_vechi, None, directie)
        strat.setGeometry(self.rect())
        strat.show()
        strat.raise_()
        # imaginea paginii noi se face după primul cadru, ca răspunsul la clic să fie imediat
        QtCore.QTimer.singleShot(0, lambda: self._porneste_tranzitie(strat))

    def _porneste_tranzitie(self, strat: "_StratTranzitie"):
        try:
            strat.hide()  # altfel ar apărea și el în imagine
            strat.nou = self._imagine_zona()
            strat.show()
        except RuntimeError:  # stratul a fost deja șters (clicuri foarte rapide)
            return
        anim = QtCore.QVariantAnimation(strat)
        anim.setDuration(self.DURATA)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.valueChanged.connect(lambda v: (setattr(strat, "t", float(v)), strat.update()))
        anim.finished.connect(strat.deleteLater)
        anim.start()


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
