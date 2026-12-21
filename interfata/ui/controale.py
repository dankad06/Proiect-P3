"""Controalele: butoane, comutatorul de pagini, selectorul de curieri, câmpul de text, rândurile de meniu."""

from __future__ import annotations

from ..qt import QtCore, QtGui, QtWidgets as W, Signal
from . import tema
from .tema import Greutate, cu_alfa

Qt = QtCore.Qt


def _inel_focus(p: QtGui.QPainter, r: QtCore.QRectF, raza: float):
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QtGui.QPen(QtGui.QColor(tema.CERNEALA), 2))
    p.drawRoundedRect(r.adjusted(1, 1, -1, -1), raza - 1, raza - 1)


def _are_focus_vizibil(w: W.QWidget) -> bool:
    """Inelul apare doar când focusul a venit din tastatură, nu după un clic."""
    return w.hasFocus() and bool(w.property("focusTastatura"))


class UrmaresteIntrarea(QtCore.QObject):
    """Reține dacă ultima acțiune a fost din tastatură. Când un buton cu focus dispare, Qt mută singur focusul
    pe următorul și îl raportează ca pe un Tab; fără asta, inelul ar apărea după un clic obișnuit."""

    tastatura = False

    def eventFilter(self, fereastra, event):
        tip = event.type()
        if tip == QtCore.QEvent.Type.KeyPress:
            UrmaresteIntrarea.tastatura = True
        elif tip == QtCore.QEvent.Type.MouseButtonPress:
            UrmaresteIntrarea.tastatura = False
        return False


class _CuFocus:
    """Ține minte de unde a venit focusul (vezi `_are_focus_vizibil`)."""

    def focusInEvent(self, event):
        F = Qt.FocusReason
        self.setProperty("focusTastatura", UrmaresteIntrarea.tastatura and event.reason() in (
            F.TabFocusReason, F.BacktabFocusReason, F.ShortcutFocusReason))
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.update()


class Buton(_CuFocus, W.QPushButton):
    """`principal`: verde plin, unul singur pe ecran. `simplu`: sticlă mai deschisă. `text`: doar text."""

    def __init__(self, text: str = "", fel: str = "simplu", icoana: str | None = None, inalt: int = 40):
        super().__init__(text)
        self.fel, self.icoana = fel, icoana
        self.lucreaza = False
        self._hover = 0.0
        self._apasat = 0.0
        self._faza = 0.0
        self.setFixedHeight(inalt)
        self.setFont(tema.font(16 if fel == "principal" else 14, Greutate.DemiBold))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._anim_hover = tema.animatie(self, 160, lambda v: self._pune("_hover", v))
        self._anim_apasat = tema.animatie(self, 130, lambda v: self._pune("_apasat", v))
        self._timer = QtCore.QTimer(self, interval=16, timeout=self._pas)
        self.pressed.connect(lambda: tema.porneste(self._anim_apasat, self._apasat, 1))
        self.released.connect(lambda: tema.porneste(self._anim_apasat, self._apasat, 0))

    def _pune(self, nume, v):
        setattr(self, nume, v)
        self.update()

    def _pas(self):
        self._faza = (self._faza + 0.022) % 1
        self.update()

    def seteaza_lucreaza(self, da: bool):
        """Cât rulează calculul, o dâră de lumină trece prin buton și clicurile se ignoră."""
        self.lucreaza = da
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, da)
        self._timer.start() if da else self._timer.stop()
        self.update()

    def sizeHint(self):
        lat = QtGui.QFontMetrics(self.font()).horizontalAdvance(self.text()) if self.text() else 0
        if not self.text():
            return QtCore.QSize(self.height(), self.height())
        margine = {"principal": 52, "simplu": 34, "text": 16}[self.fel]
        return QtCore.QSize(lat + margine + (20 if self.icoana else 0), self.height())

    minimumSizeHint = sizeHint

    def enterEvent(self, event):
        tema.porneste(self._anim_hover, self._hover, 1)

    def leaveEvent(self, event):
        tema.porneste(self._anim_hover, self._hover, 0)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        raza = r.height() / 2
        forma = QtGui.QPainterPath()
        forma.addRoundedRect(r, raza, raza)
        activ = self.isEnabled()
        text = QtGui.QColor(tema.CERNEALA)
        if self.fel == "principal":
            if not activ:
                p.fillPath(forma, cu_alfa(tema.CERNEALA, 0.10))
                text = QtGui.QColor(tema.CERNEALA_2)
            else:
                g = QtGui.QLinearGradient(r.topLeft(), r.bottomRight())
                g.setColorAt(0, QtGui.QColor(tema.VERDE).lighter(round(118 + 14 * self._hover)))
                g.setColorAt(1, QtGui.QColor(tema.VERDE_APASAT if self._apasat > 0.5 else tema.VERDE))
                p.fillPath(forma, g)
                if self.lucreaza:
                    x = r.left() + (self._faza * 1.6 - 0.3) * r.width()
                    g = QtGui.QLinearGradient(x - 90, 0, x + 90, 0)
                    for poz, a in ((0, 0), (0.5, 0.42), (1, 0)):
                        g.setColorAt(poz, cu_alfa("#CFF7B4", a))
                    p.fillPath(forma, g)
                # muchia: aceeași lumină ca pe sticlă, din stânga sus
                g = QtGui.QLinearGradient(r.topLeft(), r.bottomRight())
                for poz, a in ((0, 0.65), (0.35, 0.08), (0.7, 0.05), (1, 0.38)):
                    g.setColorAt(poz, cu_alfa("#FFFFFF", a))
                p.setPen(QtGui.QPen(QtGui.QBrush(g), 1.2))
                p.drawPath(forma)
                text = QtGui.QColor("#FFFFFF")
        elif self.fel == "simplu":
            p.fillPath(forma, cu_alfa("#FFFFFF", 0.46 + 0.34 * self._hover - 0.2 * self._apasat))
            p.setPen(QtGui.QPen(cu_alfa(tema.CERNEALA, 0.14), 1))
            p.drawPath(forma)
        elif self._hover > 0.01:
            p.fillPath(forma, cu_alfa(tema.CERNEALA, 0.07 * self._hover))
        if not activ:
            text.setAlphaF(0.62)

        y = self._apasat * 0.8
        lat = QtGui.QFontMetricsF(self.font()).horizontalAdvance(self.text())
        x = r.center().x() - (lat + (20 if self.icoana and self.text() else 0)) / 2
        if self.icoana:
            m = 16 if self.text() else min(20, r.height() * 0.5)
            x0 = x if self.text() else r.center().x() - m / 2
            tema.deseneaza_icoana(p, self.icoana, QtCore.QRectF(x0, r.center().y() - m / 2 + y, m, m), text)
            x += 20
        if self.text():
            p.setFont(self.font())
            p.setPen(text)
            p.drawText(QtCore.QRectF(x, r.top() + y, lat + 4, r.height()),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        if _are_focus_vizibil(self):
            _inel_focus(p, r, raza)


class Comutator(_CuFocus, W.QWidget):
    """Paginile aplicației: o lentilă care alunecă pe sub cuvântul ales, întinzându-se cât se mișcă."""

    schimbat = Signal(int)

    def __init__(self, nume: list[str], inalt: int = 44, spatiu: int = 22, px: int = 15):
        super().__init__()
        self.nume, self.ales, self.px = nume, 0, px
        self._sub = -1
        self.setFixedHeight(inalt)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setMouseTracking(True)
        masura = QtGui.QFontMetricsF(tema.font(px, Greutate.DemiBold))
        self._zone, x = [], 4.0
        for n in nume:
            lat = masura.horizontalAdvance(n) + 2 * spatiu
            self._zone.append(QtCore.QRectF(x, 4, lat, inalt - 8))
            x += lat
        self.setFixedWidth(round(x + 4))
        self._de_la = self._lentila = QtCore.QRectF(self._zone[0])
        self._anim = tema.animatie(self, 340, self._aluneca, QtCore.QEasingCurve.Type.Linear)

    def alege(self, i: int, anunta: bool = True):
        if i == self.ales:
            return
        self.ales = i
        self._de_la = QtCore.QRectF(self._lentila)
        tema.porneste(self._anim, 0, 1)
        if anunta:
            self.schimbat.emit(i)

    def _aluneca(self, t: float):
        # marginea dinspre țintă pornește prima, cealaltă o ajunge din urmă: lentila se lungește, ca o picătură
        def curba(x):
            x = max(0.0, min(1.0, x))
            return 1 - (1 - x) ** 3
        a, b = self._de_la, self._zone[self.ales]
        repede, incet = curba(t / 0.7), curba((t - 0.22) / 0.78)
        spre_dreapta = b.left() > a.left()
        st = a.left() + (b.left() - a.left()) * (incet if spre_dreapta else repede)
        dr = a.right() + (b.right() - a.right()) * (repede if spre_dreapta else incet)
        self._lentila = QtCore.QRectF(st, b.top(), dr - st, b.height())
        self.update()

    def _la(self, pos) -> int:
        return next((i for i, z in enumerate(self._zone) if z.contains(pos)), -1)

    def mouseMoveEvent(self, event):
        sub = self._la(event.position())
        if sub != self._sub:
            self._sub = sub
            self.setCursor(Qt.CursorShape.PointingHandCursor if sub >= 0 else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, event):
        self._sub = -1
        self.update()

    def mousePressEvent(self, event):
        i = self._la(event.position())
        if i >= 0:
            self.alege(i)

    def keyPressEvent(self, event):
        pas = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1}.get(event.key())
        if pas:
            self.alege(max(0, min(len(self.nume) - 1, self.ales + pas)))
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = self._lentila
        raza = r.height() / 2
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cu_alfa(tema.CERNEALA, 0.10))
        p.drawRoundedRect(r.translated(0, 1.5), raza, raza)
        g = QtGui.QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0, cu_alfa("#FFFFFF", 0.98))
        g.setColorAt(1, cu_alfa("#F1FBEA", 0.88))
        p.setBrush(g)
        p.drawRoundedRect(r, raza, raza)
        for i, (n, z) in enumerate(zip(self.nume, self._zone)):
            culoare = tema.CERNEALA if i in (self.ales, self._sub) else tema.CERNEALA_2
            tema.scrie(p, z, n, self.px, Greutate.DemiBold, culoare, centrat=True)
        if _are_focus_vizibil(self):
            _inel_focus(p, r, raza)


class NumarCurieri(_CuFocus, W.QWidget):
    """Câți curieri lucrează azi: un punct colorat pentru fiecare, plus și minus. Merge și cu săgețile."""

    schimbat = Signal(int)

    def __init__(self, valoare: int, maxim: int):
        super().__init__()
        self.valoare, self.maxim = valoare, maxim
        self.setFixedHeight(48)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName("Numărul de curieri")
        rand = W.QHBoxLayout(self)
        rand.setContentsMargins(0, 0, 0, 0)
        rand.setSpacing(8)
        rand.addStretch()
        self.minus, self.plus = Buton(icoana="minus", inalt=38), Buton(icoana="plus", inalt=38)
        for b, pas, nume in ((self.minus, -1, "Un curier mai puțin"), (self.plus, 1, "Un curier în plus")):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setAccessibleName(nume)
            b.clicked.connect(lambda _=False, pas=pas: self.seteaza(self.valoare + pas))
            rand.addWidget(b)
        self._stare_butoane()

    def seteaza(self, v: int, anunta: bool = True):
        v = max(1, min(self.maxim, v))
        if v != self.valoare:
            self.valoare = v
            self._stare_butoane()
            self.update()
            if anunta:
                self.schimbat.emit(v)

    def _stare_butoane(self):
        self.minus.setEnabled(self.valoare > 1)
        self.plus.setEnabled(self.valoare < self.maxim)
        self.setAccessibleDescription(f"{self.valoare}")

    def keyPressEvent(self, event):
        K = Qt.Key
        pas = {K.Key_Up: 1, K.Key_Right: 1, K.Key_Down: -1, K.Key_Left: -1}.get(event.key())
        if pas:
            self.seteaza(self.valoare + pas)
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        text = "1 curier" if self.valoare == 1 else f"{self.valoare} curieri"
        tema.scrie(p, QtCore.QRectF(0, 4, 160, 24), text, 17, Greutate.DemiBold)
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(self.maxim):
            p.setBrush(QtGui.QColor(tema.culoare_zona(i)) if i < self.valoare else cu_alfa(tema.CERNEALA, 0.16))
            p.drawRoundedRect(QtCore.QRectF(i * 18, 34, 13, 5), 2.5, 2.5)
        if _are_focus_vizibil(self):
            _inel_focus(p, QtCore.QRectF(self.rect()), 12)


class Camp(W.QLineEdit):
    """Câmp de text pe sticlă."""

    def __init__(self, indiciu: str, icoana: str | None = None):
        super().__init__()
        self.icoana = icoana
        self.setPlaceholderText(indiciu)
        self.setFont(tema.font(15))
        self.setFixedHeight(40)
        self.setFrame(False)
        self.setStyleSheet("QLineEdit { background: transparent; }")
        self.setTextMargins(36 if icoana else 14, 0, 14, 0)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setBrush(cu_alfa("#FFFFFF", 0.85 if self.hasFocus() else 0.60))
        p.setPen(QtGui.QPen(QtGui.QColor(tema.VERDE), 2) if self.hasFocus() else QtGui.QPen(cu_alfa(tema.CERNEALA, 0.30), 1))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        if self.icoana:
            tema.deseneaza_icoana(p, self.icoana, QtCore.QRectF(13, r.center().y() - 9, 18, 18), tema.CERNEALA_2)
        p.end()
        super().paintEvent(event)


class RandMeniu(_CuFocus, W.QAbstractButton):
    """Un rând dintr-o foaie: text la stânga, un detaliu la dreapta sau dedesubt."""

    def __init__(self, text: str, detaliu: str = "", sub: str = "", ales: bool = False):
        super().__init__()
        self.setText(text)
        self.detaliu, self.sub, self.ales = detaliu, sub, ales
        self.setFixedHeight(56 if sub else 42)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleDescription(f"{detaliu} {sub}".strip())

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            self.focusNextPrevChild(event.key() == Qt.Key.Key_Down)
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
        else:
            super().keyPressEvent(event)

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect())
        if self.underMouse() or self.isDown() or self.ales:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(cu_alfa(tema.CERNEALA, 0.12 if self.isDown() else 0.07))
            p.drawRoundedRect(r, 13, 13)
        zona = r.adjusted(14, 0, -14, 0)
        lat = tema.scrie(p, zona, self.detaliu, 14, culoare=tema.CERNEALA_2, dreapta=True) if self.detaliu else 0
        sus = QtCore.QRectF(zona.x(), 7, zona.width() - lat - 10, 24) if self.sub else zona.adjusted(0, 0, -lat - 10, 0)
        tema.scrie(p, sus, self.text(), 15, Greutate.DemiBold)
        if self.sub:
            tema.scrie(p, QtCore.QRectF(zona.x(), 29, zona.width(), 20), self.sub, 13, culoare=tema.CERNEALA_2)
        if _are_focus_vizibil(self):
            _inel_focus(p, r, 13)
