"""Cronologia: ziua fiecărui curier pe o axă de timp comună.

Fiecare rând e relieful traseului (din DEM) desfășurat în timp, cu opririle puse la ora la care ajunge
curierul. Când treci cu mouse-ul (sau cu săgețile ← →), harta arată unde e fiecare curier în acel moment.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from ..export import adresa_scurta
from ..orar import Orar
from ..qt import QtCore, QtGui, Signal
from . import tema
from .sticla import Scena, Sticla
from .tema import Greutate, culoare_zona, cu_alfa

Qt = QtCore.Qt
SUS, RAND, JOS = 48, 36, 16             # înălțimi: antet cu ore, un curier, margine
STANGA, DREAPTA = 62, 84                # loc pentru litera zonei și ora întoarcerii


class Cronologie(Sticla):
    secunda_aleasa = Signal(object)     # float sau None
    oprire_sub_mouse = Signal(object)   # id-ul comenzii sau None
    zona_apasata = Signal(object)

    def __init__(self, scena: Scena):
        super().__init__(scena, raza=28, alb=0.74)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName("Cronologia curierilor")
        self.orare: dict[str, Orar] = {}
        self.plecare = datetime.now()
        self.zona: str | None = None
        self.oprire: str | None = None
        self.secunda: float | None = None
        self._crestere = 1.0
        self._anim = tema.animatie(self, 1500, self._creste, QtCore.QEasingCurve.Type.InOutCubic)

    def inaltime(self) -> int:
        return SUS + RAND * max(1, len(self.orare)) + JOS

    def arata(self, orare: dict[str, Orar], plecare: datetime, nou: bool):
        self.orare, self.plecare = orare, plecare
        if nou:
            tema.porneste(self._anim, 0, 1)
        self.update()

    def _creste(self, v):
        self._crestere = v
        self.update()

    def evidentiaza(self, zona, oprire, secunda):
        if (zona, oprire, secunda) != (self.zona, self.oprire, self.secunda):
            self.zona, self.oprire, self.secunda = zona, oprire, secunda
            self.update()

    # ------------------------------------------------------------ axa
    @property
    def _total(self) -> float:
        return max((o.durata_s for o in self.orare.values()), default=1) or 1

    def _x(self, s: float) -> float:
        return STANGA + (self.width() - STANGA - DREAPTA) * s / self._total

    def _secunda_la(self, x: float) -> float:
        return max(0.0, min(self._total, (x - STANGA) / max(1, self.width() - STANGA - DREAPTA) * self._total))

    def ora(self, s: float) -> str:
        return f"{self.plecare + timedelta(seconds=s):%H:%M}"

    # ------------------------------------------------------------ desen
    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.orare:
            return
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self._deseneaza_axa(p)
        cote = [v for o in self.orare.values() for v in o.ruta.profil_altitudine]
        jos, sus = (min(cote), max(cote)) if cote else (0, 1)
        for i, (id_zona, orar) in enumerate(self.orare.items()):
            alfa = 1.0 if self.zona in (None, id_zona) else 0.28
            self._deseneaza_rand(p, i, id_zona, orar, jos, max(sus - jos, 8), alfa)
        if self.secunda is not None:
            x = self._x(self.secunda)
            p.setPen(QtGui.QPen(QtGui.QColor(tema.CERNEALA), 1.5))
            p.drawLine(QtCore.QPointF(x, SUS - 8), QtCore.QPointF(x, self.height() - JOS + 2))
        if self.hasFocus() and self.property("focusTastatura"):
            p.setPen(QtGui.QPen(QtGui.QColor(tema.CERNEALA), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QtCore.QRectF(self.rect()).adjusted(3, 3, -3, -3), 25, 25)

    def _citire(self) -> str:
        """Ce scrie pe eticheta de timp: oprirea de sub mouse sau doar ora."""
        for id_zona, orar in self.orare.items():
            for o in orar.opriri:
                if o.comanda.id == self.oprire:
                    return f"{self.ora(o.ajunge_s)}  {adresa_scurta(o.comanda.destinatie)}"
        return self.ora(self.secunda)

    def _deseneaza_axa(self, p):
        latime = self.width() - STANGA - DREAPTA
        pas = next((m for m in (5, 10, 15, 30, 60) if latime * m * 60 / self._total >= 74), 120)
        minut0 = self.plecare.hour * 60 + self.plecare.minute + self.plecare.second / 60
        eticheta = None
        if self.secunda is not None or self.oprire:
            s = self.secunda if self.secunda is not None else next(
                (o.ajunge_s for orar in self.orare.values() for o in orar.opriri if o.comanda.id == self.oprire), 0)
            text = self._citire() if self.secunda is not None or self.oprire else ""
            lat = QtGui.QFontMetricsF(tema.font(13, Greutate.DemiBold)).horizontalAdvance(text) + 22
            x = max(14, min(self._x(s) - lat / 2, self.width() - lat - 14))
            eticheta = QtCore.QRectF(x, 13, lat, 25), text
        m = (int(minut0) // pas + 1) * pas
        while (s := (m - minut0) * 60) < self._total:
            x = self._x(s)
            p.setPen(QtGui.QPen(cu_alfa(tema.CERNEALA, 0.13), 1))
            p.drawLine(QtCore.QPointF(x, SUS - 8), QtCore.QPointF(x, self.height() - JOS))
            r = QtCore.QRectF(x - 30, 14, 60, 22)
            if x > STANGA + 62 and (eticheta is None or not r.intersects(eticheta[0])):
                tema.scrie(p, r, f"{m // 60 % 24:02d}:{m % 60:02d}", 13, culoare=tema.CERNEALA_2, centrat=True)
            m += pas
        r = QtCore.QRectF(STANGA - 40, 14, 80, 22)
        if eticheta is None or not r.intersects(eticheta[0]):
            tema.scrie(p, QtCore.QRectF(STANGA, 14, 60, 22), self.ora(0), 13, Greutate.DemiBold)
        if eticheta:
            r, text = eticheta
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QtGui.QColor(tema.CERNEALA))
            p.drawRoundedRect(r, 12.5, 12.5)
            tema.scrie(p, r.adjusted(11, 0, -9, 1), text, 13, Greutate.DemiBold, "#FFFFFF")

    def _deseneaza_rand(self, p, i, id_zona, orar, cota_jos, cota_interval, alfa):
        culoare = culoare_zona(i)
        baza = SUS + RAND * (i + 1) - 10
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cu_alfa(culoare, alfa))
        p.drawEllipse(QtCore.QPointF(34, baza - 8), 11, 11)
        tema.scrie(p, QtCore.QRectF(23, baza - 18, 22, 21), id_zona, 14, Greutate.Bold, "#FFFFFF", centrat=True)

        capat = orar.durata_s * self._crestere
        x0, x1 = self._x(0), self._x(capat)
        if orar.ruta.profil_altitudine:      # relieful, eșantionat la fiecare 3 px
            relief = QtGui.QPolygonF([QtCore.QPointF(x0, baza)])
            x = x0
            while True:
                x = min(x, x1)
                cota = orar.altitudine_la(self._secunda_la(x))
                relief.append(QtCore.QPointF(x, baza - 3 - 21 * (cota - cota_jos) / cota_interval))
                if x >= x1:
                    break
                x += 3
            relief.append(QtCore.QPointF(x1, baza))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(cu_alfa(culoare, 0.30 * alfa))
            p.drawPolygon(relief)
        p.setPen(QtGui.QPen(cu_alfa(culoare, alfa), 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QtCore.QPointF(x0, baza), QtCore.QPointF(x1, baza))
        for o in orar.opriri:
            if o.ajunge_s > capat:
                break
            r = 6.5 if o.comanda.id == self.oprire else 4.2
            p.setPen(QtGui.QPen(cu_alfa(culoare, alfa), 2.4))
            p.setBrush(cu_alfa("#FFFFFF", alfa))
            p.drawEllipse(QtCore.QPointF(self._x((o.ajunge_s + o.pleaca_s) / 2), baza), r, r)
        if self._crestere > 0.97:
            tema.scrie(p, QtCore.QRectF(x1 + 10, baza - 14, 60, 22), self.ora(orar.durata_s), 15, Greutate.DemiBold,
                       cu_alfa(tema.CERNEALA, 0.45 + 0.55 * (alfa == 1)))

    # ------------------------------------------------------------ mouse și tastatură
    def _zona_la(self, y: float) -> str | None:
        i = int((y - SUS + 4) // RAND)
        return list(self.orare)[i] if 0 <= i < len(self.orare) and y > SUS - 4 else None

    def mouseMoveEvent(self, event):
        pos = event.position()
        if not self.orare or not STANGA - 12 <= pos.x() <= self.width() - DREAPTA + 12:
            self.leaveEvent(event)
            return
        oprire = None
        id_zona = self._zona_la(pos.y())
        if id_zona:
            apropiate = [(abs(self._x((o.ajunge_s + o.pleaca_s) / 2) - pos.x()), o.comanda.id)
                         for o in self.orare[id_zona].opriri]
            d, cid = min(apropiate, default=(99, None))
            oprire = cid if d < 9 else None
        self.setCursor(Qt.CursorShape.PointingHandCursor if id_zona else Qt.CursorShape.ArrowCursor)
        self.secunda_aleasa.emit(self._secunda_la(pos.x()))
        self.oprire_sub_mouse.emit(oprire)

    def leaveEvent(self, event):
        self.secunda_aleasa.emit(None)
        self.oprire_sub_mouse.emit(None)

    def mousePressEvent(self, event):
        zona = self._zona_la(event.position().y())
        if zona:
            self.zona_apasata.emit(zona)
        event.accept()

    def keyPressEvent(self, event):
        pas = {Qt.Key.Key_Left: -60, Qt.Key.Key_Right: 60}.get(event.key())
        if pas:
            self.secunda_aleasa.emit(max(0.0, min(self._total, (self.secunda or 0) + pas)))
        else:
            super().keyPressEvent(event)

    def focusInEvent(self, event):
        F = Qt.FocusReason
        self.setProperty("focusTastatura", event.reason() in (F.TabFocusReason, F.BacktabFocusReason))
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.secunda_aleasa.emit(None)
