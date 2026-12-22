"""Harta din fișa de livrare: ce se vede și unde cade fiecare lucru, în pixelii unei suprafețe w × h.

PDF-ul o pictează cu QPainter, HTML-ul o scrie ca SVG; geometria e aceeași.
"""

from __future__ import annotations

from .fisa import FisaCurier
from .contracte import Planificare
from .qt import QtCore, QtGui
from .ui import geodate, tema
from .ui.harta import Harta, nume_strazi, vedere_pentru


class HartaFisa:
    RAZA = 10

    def __init__(self, plan: Planificare, curieri: list[FisaCurier], w: float, h: float):
        self.w, self.h = w, h
        depozit = (plan.depozit.lat, plan.depozit.lon)
        puncte = [depozit]
        for c in curieri:
            puncte += [(r.comanda.lat, r.comanda.lon) for r in c.randuri] + list(c.ruta.puncte if c.ruta else ())
        self.vedere = vedere_pentru([geodate.in_plan(*q) for q in puncte], w, h,
                                    QtCore.QRectF(0, 0, w, h).adjusted(26, 26, -26, -26))
        self.depozit = self._la(*depozit)
        self.rute = [(c, Harta._rareste(self._la(*q) for q in c.ruta.puncte)) for c in curieri
                     if c.ruta and len(c.ruta.puncte) > 1]
        self.opriri = [(c, r, self._la(r.comanda.lat, r.comanda.lon)) for c in curieri for r in c.randuri]
        Harta._departeaza([q for _, _, q in self.opriri], 2 * self.RAZA - 1)

    def _la(self, lat: float, lon: float) -> QtCore.QPointF:
        x, y = geodate.in_plan(lat, lon)
        v = self.vedere
        return QtCore.QPointF((x - v.x) * v.scara + self.w / 2, (y - v.y) * v.scara + self.h / 2)

    def nume(self) -> list[tuple[str, float, float, float]]:
        return list(nume_strazi(geodate.fundal(), self.vedere, self.w, self.h, QtGui.QFontMetricsF(tema.font(11))))
