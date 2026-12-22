"""Fișa de livrare ca PDF: o pagină cu planul zilei, apoi câte una pentru fiecare curier.

E desenată direct cu QPainter pe QPdfWriter, deci harta și textul rămân vectoriale la orice mărire.
Unitatea de lucru e zecimea de punct tipografic (fonturile se cer în pixeli întregi, iar 1 pt ar fi prea
grosolan): 10 unități = 1 pt, o pagină A4 are 5950 × 8420.
"""

from __future__ import annotations

from pathlib import Path

from . import config
from .export import cu_numar, format_durata, format_km
from .fisa import Fisa, FisaCurier, RandFisa
from .fisa_harta import HartaFisa
from .qt import QtCore, QtGui, QtSvg
from .ui import tema
from .ui.harta import Harta, _scrie_strazi, picteaza_strazi
from .ui import geodate
from .ui.tema import Greutate, scrie as text

Qt = QtCore.Qt
R = QtCore.QRectF
LAT, INALT, M = 5950, 8420, 400            # pagina și marginea
UTIL = LAT - 2 * M
JOS = INALT - 560                          # sub linia asta stă doar subsolul
RAND = 270                                 # un rând de tabel
LINIE, FOND_HARTA = "#C9DCCB", "#D3EACF"


def scrie(fisa: Fisa, cale: Path):
    pdf = QtGui.QPdfWriter(str(cale))
    pdf.setPageSize(QtGui.QPageSize(QtGui.QPageSize.PageSizeId.A4))
    pdf.setPageMargins(QtCore.QMarginsF(0, 0, 0, 0))
    pdf.setResolution(1200)
    pdf.setTitle(fisa.titlu)
    pdf.setCreator("EcoRoute Dispatcher")
    p = QtGui.QPainter()
    if not p.begin(pdf):
        raise OSError("fișierul nu poate fi scris (e deschis în alt program?)")
    try:
        _Desen(fisa, pdf, p).tot()
    finally:
        p.end()


class _Desen:
    def __init__(self, fisa: Fisa, pdf: QtGui.QPdfWriter, p: QtGui.QPainter):
        self.fisa, self.pdf, self.p = fisa, pdf, p
        p.scale(pdf.resolution() / 720, pdf.resolution() / 720)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        # întâi împărțim rândurile pe pagini, ca subsolul să poată spune „2 din 5”
        self.pagini: list[tuple[FisaCurier, list[RandFisa], bool]] = []
        for c in fisa.curieri:
            prima, restul = int((JOS - 4070) // RAND) - 1, int((JOS - 1300) // RAND) - 1     # loc și de „Înapoi la depozit”
            self.pagini.append((c, c.randuri[:prima], True))
            for i in range(prima, len(c.randuri), restul):
                self.pagini.append((c, c.randuri[i:i + restul], False))

    def tot(self):
        self._planul_zilei()
        self._subsol(1)
        for nr, (c, randuri, prima) in enumerate(self.pagini, 2):
            self.pdf.newPage()
            self._curier(c, randuri, prima, ultima=not randuri or randuri[-1] is c.randuri[-1])
            self._subsol(nr)

    # ------------------------------------------------------------ piese
    def _linie(self, y: float, x0: float = M, x1: float = LAT - M, culoare: str = LINIE, grosime: float = 7):
        self.p.setPen(QtGui.QPen(QtGui.QColor(culoare), grosime))
        self.p.drawLine(QtCore.QPointF(x0, y), QtCore.QPointF(x1, y))

    def _paragraf(self, y: float, continut: str, px: float, culoare: str = tema.CERNEALA, latime: float = UTIL) -> float:
        """Text pe mai multe rânduri. Întoarce y-ul de sub el."""
        self.p.setFont(tema.font(px))
        self.p.setPen(QtGui.QColor(culoare))
        zona = R(M, y, latime, 2000)
        flaguri = int(Qt.TextFlag.TextWordWrap) | int(Qt.AlignmentFlag.AlignLeft.value)
        ocupat = self.p.boundingRect(zona, flaguri, continut)
        self.p.drawText(zona, flaguri, continut)
        return y + ocupat.height()

    def _insigna(self, c: FisaCurier, centru: QtCore.QPointF, raza: float):
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QtGui.QColor(c.culoare))
        self.p.drawEllipse(centru, raza, raza)
        text(self.p, R(centru.x() - raza, centru.y() - raza, 2 * raza, 2 * raza), c.zona, raza * 1.15,
             Greutate.DemiBold, "#FFFFFF", centrat=True)

    def _harta(self, zona: R, curieri: list[FisaCurier]):
        """O bucată din harta aplicației. 7,5 unități = un pixel de hartă, ca numele străzilor să aibă ~8 pt."""
        p, k = self.p, 7.5
        h = HartaFisa(self.fisa.plan, curieri, zona.width() / k, zona.height() / k)
        p.save()
        contur = QtGui.QPainterPath()
        contur.addRoundedRect(zona, 130, 130)
        p.setClipPath(contur)
        p.fillRect(zona, QtGui.QColor(FOND_HARTA))
        p.translate(zona.topLeft())
        p.scale(k, k)
        picteaza_strazi(p, h.vedere, h.w, h.h, tipar=True)
        if h.vedere.scara >= 0.12:
            _scrie_strazi(p, geodate.fundal(), h.vedere, h.w, h.h)
        for culoare, grosime in ((None, 7.5), ("zona", 4.2)):
            for c, linie in h.rute:
                p.setPen(QtGui.QPen(QtGui.QColor(c.culoare if culoare else "#FFFFFF"), grosime, Qt.PenStyle.SolidLine,
                                    Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolyline(QtGui.QPolygonF(linie))
        for c, r, pt in h.opriri:
            p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), 2))
            p.setBrush(QtGui.QColor(c.culoare))
            p.drawEllipse(pt, h.RAZA, h.RAZA)
            text(p, R(pt.x() - 14, pt.y() - 10, 28, 20), str(r.numar), 12, Greutate.DemiBold, "#FFFFFF", centrat=True)
        Harta._semn_depozit(p, h.depozit, 1.0)
        p.restore()

    def _subsol(self, nr: int):
        y = INALT - 420
        self._linie(y)
        zona = R(M, y + 60, UTIL, 140)
        text(self.p, zona, f"{self.fisa.plan.depozit.nume}, {self.fisa.plecare:%d.%m.%Y}. "
             "EcoSpeed Courier, făcut cu EcoRoute Dispatcher. Străzi: © OpenStreetMap.", 80, culoare=tema.CERNEALA_2)
        text(self.p, zona, f"{nr} din {len(self.pagini) + 1}", 80, Greutate.DemiBold, tema.CERNEALA_2, dreapta=True)

    # ------------------------------------------------------------ pagina 1
    def _planul_zilei(self):
        p, f = self.p, self.fisa
        QtSvg.QSvgRenderer(str(config.ASSETS / "emblema.svg")).render(p, R(LAT - M - 700, M, 700, 374))
        text(p, R(M, M - 30, UTIL - 900, 400), "Fișa de livrare", 330, Greutate.DemiBold)
        text(p, R(M, M + 400, UTIL - 900, 200), f"{f.plan.depozit.nume}, {f.plecare:%d.%m.%Y}", 150, Greutate.DemiBold,
             tema.VERDE)
        y = self._paragraf(M + 680, f.rezumat, 115)
        y = self._paragraf(y + 40, f.vreme, 100, tema.CERNEALA_2)

        tabel = 330 + 400 * len(f.curieri)
        jos_harta = max(y + 1700, min(y + 200 + 4300, JOS - tabel - 250))
        self._harta(R(M, y + 200, UTIL, jos_harta - y - 200), f.curieri)

        coloane = [("Curier", 0, 700), ("Comenzi", 700, 520), ("Distanță", 1220, 600), ("Durată", 1820, 720),
                   ("Pleacă", 2540, 480), ("Revine", 3020, 480), ("Preluat de (nume, semnătură)", 3560, UTIL - 3560)]
        y = jos_harta + 200
        for nume, x, lat in coloane:
            text(p, R(M + x, y, lat, 150), nume, 85, culoare=tema.CERNEALA_2)
        y += 190
        self._linie(y, culoare=tema.CERNEALA, grosime=10)
        for c in f.curieri:
            self._insigna(c, QtCore.QPointF(M + 130, y + 200), 115)
            valori = ["", str(len(c.randuri))] + ([format_km(c.ruta.distanta_m), format_durata(c.ruta.durata_s), c.pleaca,
                                                   c.intoarce] if c.ruta else ["fără rută", "", "", ""])
            for (_, x, lat), v in zip(coloane, valori):
                text(p, R(M + x, y, lat, 400), v, 110, Greutate.DemiBold)
            y += 400
            self._linie(y)

    # ------------------------------------------------------------ pagina unui curier
    def _curier(self, c: FisaCurier, randuri: list[RandFisa], prima: bool, ultima: bool):
        p = self.p
        self._insigna(c, QtCore.QPointF(M + 210, M + 210), 210)
        text(p, R(M + 540, M - 20, 3000, 260), f"Curier {c.zona}" + ("" if prima else ", continuare"), 220, Greutate.DemiBold)
        text(p, R(M + 540, M + 240, 3400, 180), c.rezumat, 110, culoare=tema.CERNEALA_2)
        if c.ruta:
            text(p, R(M, M - 20, UTIL, 260), f"{c.pleaca} – {c.intoarce}", 200, Greutate.DemiBold, dreapta=True)
            text(p, R(M, M + 240, UTIL, 180), format_durata(c.ruta.durata_s), 110, culoare=tema.CERNEALA_2, dreapta=True)
        y = M + 600
        if prima:       # cu puține opriri rămâne loc, așa că harta crește
            harta = max(2400, min(4300, JOS - 4070 + 2400 - RAND * (len(randuri) + 1)))
            self._harta(R(M, y, UTIL, harta), [c])
            y += harta + 60
            self._relief(c, y, 330)
            y += 330 + 90

        coloane = [("Ora", 380, 480), ("Adresă", 880, 2150), ("Comandă", 3080, 560), ("Predat", 3640, 400),
                   ("Primit de (semnătură)", 4060, UTIL - 4060)]
        for nume, x, lat in coloane:
            text(p, R(M + x, y, lat, 150), nume, 85, culoare=tema.CERNEALA_2)
        y += 180
        self._linie(y, culoare=tema.CERNEALA, grosime=10)
        for r in randuri:
            mijloc = y + RAND / 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QtGui.QColor(c.culoare))
            p.drawEllipse(QtCore.QPointF(M + 130, mijloc), 88, 88)
            text(p, R(M, y, 260, RAND), str(r.numar), 100, Greutate.DemiBold, "#FFFFFF", centrat=True)
            text(p, R(M + 380, y, 480, RAND), r.ora, 110, Greutate.DemiBold)
            text(p, R(M + 880, y, 2150, RAND), r.comanda.destinatie, 110)
            text(p, R(M + 3080, y, 560, RAND), r.comanda.id, 110, culoare=tema.CERNEALA_2)
            p.setPen(QtGui.QPen(QtGui.QColor(tema.CERNEALA_2), 10))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(R(M + 3720, mijloc - 65, 130, 130), 28, 28)
            y += RAND
            self._linie(y)
        if ultima and c.ruta:
            text(p, R(M + 380, y + 60, 480, 180), c.intoarce, 110, Greutate.DemiBold)
            text(p, R(M + 880, y + 60, 3000, 180), "Înapoi la depozit", 110, culoare=tema.CERNEALA_2)

    def _relief(self, c: FisaCurier, y: float, inalt: float):
        """Profilul traseului: curierul vede dinainte unde are de urcat."""
        profil = c.ruta.profil_altitudine if c.ruta else ()
        if len(profil) < 2:
            return
        p, jos, sus = self.p, min(profil), max(profil)
        stanga, lat = M + 620, UTIL - 620
        baza = y + inalt - 20
        puncte = [QtCore.QPointF(stanga + lat * i / (len(profil) - 1),
                                 baza - 40 - (a - jos) / max(sus - jos, 8) * (inalt - 90)) for i, a in enumerate(profil)]
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(tema.cu_alfa(c.culoare, 0.28))
        p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(stanga, baza), *puncte, QtCore.QPointF(stanga + lat, baza)]))
        self._linie(baza, stanga, stanga + lat, c.culoare, 16)
        text(p, R(M, y + 40, 600, 140), "Altitudine", 85, culoare=tema.CERNEALA_2)
        text(p, R(M, y + 170, 600, 140), f"{jos:.0f}–{sus:.0f} m", 95, Greutate.DemiBold)
