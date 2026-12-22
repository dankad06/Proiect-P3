"""Harta desenată: străzile Timișoarei direct pe gradientul verde, sub toată fereastra.

Merge offline și e stratul implicit. Se trage cu mouse-ul, se mărește din rotiță, iar un clic pe o oprire
sau pe o rută alege zona. Străzile (mii de linii) se desenează pe alt fir, într-o imagine puțin mai mare
decât fereastra; cât timp harta se mișcă, imaginea aceea e doar deplasată și scalată.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..contracte import Depozit, Planificare
from ..orar import Orar
from ..qt import QtCore, QtGui, QtWidgets as W, Signal
from . import geodate, lucru, tema
from .sticla import Scena
from .tema import Greutate, culoare_zona, cu_alfa

Qt = QtCore.Qt
MARJA = 1.24            # cât de mare e imaginea cu străzi față de fereastră
SCARA_MIN, SCARA_MAX = 0.075, 2.2       # px pe metru


@dataclass
class Vedere:
    """Ce se vede: centrul (metri, vezi `geodate`) și câți pixeli are un metru."""
    x: float = 0.0
    y: float = 0.0
    scara: float = 0.16


@dataclass
class StareHarta:
    """Ce arată harta. O schimbă doar fereastra, prin `Harta.arata`."""
    depozite: list[Depozit] = field(default_factory=list)
    plan: Planificare | None = None
    orare: dict[str, Orar] = field(default_factory=dict)
    zona: str | None = None                 # zona aleasă; celelalte se estompează
    oprire: str | None = None               # comanda evidențiată
    secunda: float | None = None            # momentul arătat din cronologie: unde sunt curierii
    mod_depozite: bool = False              # toate depozitele, cu nume
    punct: tuple[float, float] | None = None    # adresa căutată pe pagina Depozite
    apropiat: Depozit | None = None


def vedere_pentru(xy: list[tuple[float, float]], w: float, h: float, liber: QtCore.QRectF) -> Vedere:
    """Vederea în care toate punctele (metri) încap în dreptunghiul `liber` al unei suprafețe w × h."""
    x0, x1 = min(q[0] for q in xy), max(q[0] for q in xy)
    y0, y1 = min(q[1] for q in xy), max(q[1] for q in xy)
    scara = min(max(liber.width(), 80) / max(x1 - x0, 500), max(liber.height(), 80) / max(y1 - y0, 500))
    scara = max(SCARA_MIN, min(0.6, scara))
    return Vedere((x0 + x1) / 2 + (w / 2 - liber.center().x()) / scara,
                  (y0 + y1) / 2 + (h / 2 - liber.center().y()) / scara, scara)


def _cu_varianta_mica(img: QtGui.QImage, w: float, h: float) -> dict[bool, QtGui.QImage]:
    """{fin: imagine}. Varianta mică (un pixel logic = un pixel) se folosește cât timp harta se mișcă."""
    mic = img.scaled(round(w), round(h), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    mic.setDevicePixelRatio(1)
    return {True: img, False: mic}


def picteaza_strazi(p: QtGui.QPainter, v: Vedere, w: float, h: float, tipar: bool = False):
    """Străzile, pe o suprafață w × h cu originea în stânga sus. `tipar`: pentru fișa PDF, fără alei."""
    f = geodate.fundal()
    vizibil = QtCore.QRectF(v.x - w / 2 / v.scara, v.y - h / 2 / v.scara, w / v.scara, h / v.scara)
    z = v.scara / 0.16
    stil = [("alee", 0.34, 0.9 * min(2.0, z ** 0.6)), ("santier", 0.75, 1.8 * z ** 0.6), ("mica", 0.62, 1.7 * z ** 0.75),
            ("medie", 0.80, 2.9 * z ** 0.75), ("mare", 0.92, 4.2 * z ** 0.7)]
    p.save()
    p.translate(w / 2, h / 2)
    p.scale(v.scara, v.scara)
    p.translate(-v.x, -v.y)
    for clasa, alfa, latime in stil:
        if clasa == "alee" and (v.scara < 0.09 or tipar):
            continue
        creion = _creion("#FFFFFF", 1.0 if tipar else alfa, latime, intrerupt=clasa == "santier")
        if tipar:                       # la 1200 dpi un „pixel” nu se vede: grosimea se dă în metri
            creion.setCosmetic(False)
            creion.setWidthF(latime / v.scara)
        p.setPen(creion)
        for poligon, dreptunghi in f.strazi[clasa]:
            if dreptunghi.intersects(vizibil):
                p.drawPolyline(poligon)
    p.restore()


def _creion(culoare, alfa, latime_px, capat=Qt.PenCapStyle.RoundCap, intrerupt=False) -> QtGui.QPen:
    c = QtGui.QPen(cu_alfa(culoare, alfa), latime_px, Qt.PenStyle.SolidLine, capat, Qt.PenJoinStyle.RoundJoin)
    c.setCosmetic(True)       # grosime în pixeli, nu în metri
    if intrerupt:
        c.setCapStyle(Qt.PenCapStyle.FlatCap)
        c.setDashPattern([2.5, 2.5])
    return c


def _deseneaza_strazi(v: Vedere, w: float, h: float, dpr: float) -> tuple[Vedere, float, float, dict]:
    """Rulează pe alt fir. Imagine transparentă: gradientul de dedesubt rămâne fix când harta se mișcă."""
    f = geodate.fundal()
    img = QtGui.QImage(round(w * dpr), round(h * dpr), QtGui.QImage.Format.Format_ARGB32_Premultiplied)
    img.setDevicePixelRatio(dpr)
    img.fill(0)
    p = QtGui.QPainter(img)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    vizibil = QtCore.QRectF(v.x - w / 2 / v.scara, v.y - h / 2 / v.scara, w / v.scara, h / v.scara)
    p.save()
    p.translate(w / 2, h / 2)
    p.scale(v.scara, v.scara)
    p.translate(-v.x, -v.y)
    for poligon, dreptunghi, groasa in f.curbe:
        if dreptunghi.intersects(vizibil):
            p.setPen(_creion("#0B5B3E", 0.42 if groasa else 0.24, 1.4 if groasa else 1.0, Qt.PenCapStyle.FlatCap))
            p.drawPolyline(poligon)
    p.restore()
    picteaza_strazi(p, v, w, h)
    if v.scara >= 0.15:
        _scrie_strazi(p, f, v, w, h)
    if f.zona:
        _stinge_marginea(p, f.zona, v, w, h)
    p.end()
    return v, w, h, _cu_varianta_mica(img, w, h)


def _stinge_marginea(p: QtGui.QPainter, zona: QtCore.QRectF, v: Vedere, w: float, h: float):
    """Datele au o margine, dar orașul nu: pe ultimul kilometru străzile se topesc în gradient."""
    x0, x1 = ((x - v.x) * v.scara + w / 2 for x in (zona.left(), zona.right()))
    y0, y1 = ((y - v.y) * v.scara + h / 2 for y in (zona.top(), zona.bottom()))
    lat = 1000 * v.scara
    p.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_DestinationIn)
    for a, b, orizontal in ((x0, x0 + lat, True), (x1, x1 - lat, True), (y0, y0 + lat, False), (y1, y1 - lat, False)):
        g = QtGui.QLinearGradient(*((a, 0, b, 0) if orizontal else (0, a, 0, b)))
        g.setColorAt(0, QtGui.QColor(0, 0, 0, 0))
        g.setColorAt(1, QtGui.QColor(0, 0, 0, 255))
        p.fillRect(QtCore.QRectF(0, 0, w, h), g)


def _scrie_strazi(p: QtGui.QPainter, f: geodate.Fundal, v: Vedere, w: float, h: float):
    scris = tema.font(11 if v.scara < 0.5 else 12)
    masura = QtGui.QFontMetricsF(scris)
    for nume, mx, my, unghi in nume_strazi(f, v, w, h, masura):
        p.save()
        p.translate(mx, my)
        p.rotate(unghi)
        cale = QtGui.QPainterPath()
        cale.addText(-masura.horizontalAdvance(nume) / 2, masura.capHeight() / 2, scris, nume)
        p.strokePath(cale, QtGui.QPen(QtGui.QColor(238, 250, 236, 225), 3.2, Qt.PenStyle.SolidLine,
                                      Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.fillPath(cale, cu_alfa(tema.CERNEALA_2, 0.95))
        p.restore()


def nume_strazi(f: geodate.Fundal, v: Vedere, w: float, h: float, masura: QtGui.QFontMetricsF):
    """(nume, x, y, unghi) pentru străzile care au loc de nume: o porțiune destul de dreaptă și de lungă."""
    puse: list[tuple[str, float, float, float]] = []
    for nume, puncte in f.nume:
        ecran = [((x - v.x) * v.scara + w / 2, (y - v.y) * v.scara + h / 2) for x, y in puncte]
        if not any(0 < x < w and 0 < y < h for x, y in ecran):
            continue
        lat = masura.horizontalAdvance(nume)
        for a, b in _portiuni_drepte(ecran, lat + 10):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if not (0 < mx < w and 0 < my < h):
                continue
            if any(math.hypot(mx - x, my - y) < (320 if nume == n else (lat + l) / 2 + 8) for n, x, y, l in puse):
                continue
            unghi = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            puse.append((nume, mx, my, lat))
            yield nume, mx, my, unghi - 180 if unghi > 90 else unghi + 180 if unghi < -90 else unghi


def _portiuni_drepte(linie: list[tuple[float, float]], lungime: float):
    """Porțiuni disjuncte de cel puțin `lungime` px care se abat cu sub 2,5 px de la linia dreaptă."""
    i = 0
    while i < len(linie) - 1:
        gasit = None
        for j in range(i + 1, len(linie)):
            a, b = linie[i], linie[j]
            d = math.dist(a, b)
            if d < lungime:
                continue
            abatere = max((abs((b[0] - a[0]) * (a[1] - q[1]) - (a[0] - q[0]) * (b[1] - a[1])) / d
                           for q in linie[i + 1:j]), default=0)
            if abatere < 2.5:
                gasit = j
            break
        if gasit:
            yield linie[i], linie[gasit]
            i = gasit
        else:
            i += 1


def _iesire_arc(x: float) -> float:
    """0 → 1 cu o mică depășire la final, ca un arc."""
    x = max(0.0, min(1.0, x)) - 1
    return 1 + 2.4 * x ** 3 + 1.4 * x ** 2


def _infasuratoare(puncte: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Înfășurătoarea convexă (monotone chain)."""
    p = sorted(set(puncte))
    if len(p) <= 2:
        return p

    def jumatate(sir):
        r = []
        for q in sir:
            while len(r) >= 2 and ((r[-1][0] - r[-2][0]) * (q[1] - r[-2][1])
                                   - (r[-1][1] - r[-2][1]) * (q[0] - r[-2][0])) <= 0:
                r.pop()
            r.append(q)
        return r[:-1]

    return jumatate(p) + jumatate(p[::-1])


class Harta(W.QWidget):
    zona_apasata = Signal(object)          # id-ul zonei sau None (clic în gol)
    oprire_sub_mouse = Signal(object)      # id-ul comenzii sau None
    punct_ales = Signal(float, float)      # pagina Depozite: clic pe hartă
    depozit_apasat = Signal(str)

    def __init__(self, scena: Scena):
        super().__init__(scena)
        self.scena = scena
        self.setMouseTracking(True)
        self.stare = StareHarta()
        self.vedere = Vedere()
        self.margini = QtCore.QMargins(40, 40, 40, 40)      # cât acoperă panourile
        self._strat = None                  # ultima imagine cu străzi: (Vedere, w, h, QImage)
        self._plan_desenat = None           # la fel, pentru zone și rute: (cheie, strat)
        self._cerere = 0
        self._opac_strazi = 0.0
        self._gradient: dict[tuple[int, int], QtGui.QImage] = {}
        self._murdar = True
        self._trage: QtCore.QPointF | None = None
        self._a_tras = False
        self._opriri_ecran: list[tuple[str, str | None, QtCore.QPointF]] = []

        self._amanare = QtCore.QTimer(self, singleShot=True, interval=90, timeout=self._s_a_oprit)
        self._aparitie, self._selectie = 1.0, 1.0
        self._zona_veche: str | None = None
        C = QtCore.QEasingCurve.Type
        self._anim_strazi = tema.animatie(self, 500, lambda v: self._pune("_opac_strazi", v))
        self._anim_aparitie = tema.animatie(self, 1500, lambda v: self._pune("_aparitie", v), C.InOutCubic)
        self._anim_selectie = tema.animatie(self, 260, lambda v: self._pune("_selectie", v))
        self._anim_vedere = tema.animatie(self, 650, self._zboara, C.InOutCubic)
        self._zbor: tuple[Vedere, Vedere] | None = None

    # ------------------------------------------------------------ stare
    def _pune(self, nume, valoare):
        setattr(self, nume, valoare)
        self.redeseneaza()

    def redeseneaza(self):
        self._murdar = True
        self.update()

    def arata(self, stare: StareHarta, plan_nou: bool = False):
        if stare.zona != self.stare.zona:
            self._zona_veche = self.stare.zona
            tema.porneste(self._anim_selectie, 0, 1)
        self.stare = stare
        if plan_nou:
            tema.porneste(self._anim_aparitie, 0, 1)
        self.redeseneaza()

    def incadreaza(self, animat: bool = True):
        """Aduce în zona liberă (neacoperită de panouri) tot ce contează acum."""
        s = self.stare
        puncte = []
        if s.mod_depozite or not s.plan:
            puncte = [(d.lat, d.lon) for d in s.depozite] + ([s.punct] if s.punct else [])
        elif s.zona and s.zona in s.orare:
            puncte = s.orare[s.zona].puncte
        else:
            puncte = [(c.lat, c.lon) for c in s.plan.comenzi] + [(s.plan.depozit.lat, s.plan.depozit.lon)]
            for o in s.orare.values():
                puncte += o.puncte
        if not puncte or self.width() < 50:
            return
        xy = [geodate.in_plan(*pt) for pt in puncte]
        liber = QtCore.QRectF(self.rect().marginsRemoved(self.margini)).adjusted(34, 34, -34, -34)
        self._muta(vedere_pentru(xy, self.width(), self.height(), liber), animat)

    def mareste(self, factor: float, in_jurul: QtCore.QPointF | None = None, animat: bool = True):
        liber = QtCore.QRectF(self.rect().marginsRemoved(self.margini))
        c = in_jurul or liber.center()
        baza = self._zbor[1] if self._zbor else self.vedere
        scara = max(SCARA_MIN, min(SCARA_MAX, baza.scara * factor))
        dx, dy = c.x() - self.width() / 2, c.y() - self.height() / 2
        self._muta(Vedere(baza.x + dx / baza.scara - dx / scara, baza.y + dy / baza.scara - dy / scara, scara), animat)

    def _pe_oras(self, v: Vedere) -> Vedere:
        """Centrul nu poate pleca în afara orașului: dincolo de el nu e nimic de văzut."""
        zona = geodate.zona()
        if zona is None:
            return v
        return Vedere(max(zona.left(), min(zona.right(), v.x)), max(zona.top(), min(zona.bottom(), v.y)), v.scara)

    def _muta(self, tinta: Vedere, animat: bool):
        tinta = self._pe_oras(tinta)
        self._anim_vedere.stop()
        if animat and self.isVisible():
            self._zbor = (self.vedere, tinta)
            tema.porneste(self._anim_vedere, 0, 1)
        else:
            self._zbor = None
            self.vedere = tinta
            self._amanare.start()
            self.redeseneaza()

    def _zboara(self, t: float):
        if not self._zbor:
            return
        a, b = self._zbor
        scara = a.scara * (b.scara / a.scara) ** t
        # centrul se mișcă proporțional cu scara, altfel zborul „înoată” când se și mărește
        u = t if abs(b.scara - a.scara) < 1e-6 else (1 / a.scara - 1 / scara) / (1 / a.scara - 1 / b.scara)
        self.vedere = Vedere(a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u, scara)
        if t >= 1:
            self._zbor = None
        self._amanare.start()
        self.redeseneaza()

    def _se_misca(self) -> bool:
        return self._amanare.isActive() or self._zbor is not None or self._a_tras

    def _s_a_oprit(self):
        self._cere_strazi()
        self.redeseneaza()

    # ------------------------------------------------------------ străzi
    def _cere_strazi(self):
        if self.width() < 50:
            return
        self._cerere += 1
        nr = self._cerere
        v = Vedere(self.vedere.x, self.vedere.y, self.vedere.scara)

        def gata(strat):
            if nr != self._cerere:
                return      # între timp harta s-a mutat în altă parte
            prima = self._strat is None
            self._strat = strat
            if prima:
                tema.porneste(self._anim_strazi, 0, 1)
            self.redeseneaza()

        lucru.ruleaza(_deseneaza_strazi, v, self.width() * MARJA, self.height() * MARJA, self.devicePixelRatioF(),
                      gata=gata)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._amanare.start()
        self._murdar = True

    # ------------------------------------------------------------ proiecție
    def pe_ecran(self, lat: float, lon: float) -> QtCore.QPointF:
        x, y = geodate.in_plan(lat, lon)
        v = self.vedere
        return QtCore.QPointF((x - v.x) * v.scara + self.width() / 2, (y - v.y) * v.scara + self.height() / 2)

    def la(self, pos: QtCore.QPointF) -> tuple[float, float]:
        v = self.vedere
        return geodate.din_plan((pos.x() - self.width() / 2) / v.scara + v.x,
                                (pos.y() - self.height() / 2) / v.scara + v.y)

    # ------------------------------------------------------------ cadrul
    def paintEvent(self, event):
        if self._murdar or self.scena.cadru() is None:
            self._murdar = False
            # Cât timp se mișcă, cadrul se compune la rezoluție logică: de trei ori mai puțini pixeli
            # pe un ecran scalat la 175 %, iar în mișcare diferența nu se vede.
            fin = not self._se_misca() or self.devicePixelRatioF() < 1.2
            dpr = self.devicePixelRatioF() if fin else 1.0
            self.scena.pune_cadru(self._compune(dpr, fin), dpr)
        dpr = self.scena.dpr
        r = QtCore.QRectF(event.rect())
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform, dpr != self.devicePixelRatioF())
        p.drawImage(r, self.scena.cadru(), QtCore.QRectF(r.x() * dpr, r.y() * dpr, r.width() * dpr, r.height() * dpr))

    def _compune(self, dpr: float, fin: bool) -> QtGui.QImage:
        marime = (round(self.width() * dpr), round(self.height() * dpr))
        if marime not in self._gradient:
            if len(self._gradient) > 1:
                self._gradient.clear()
            self._gradient[marime] = tema.gradient_verde(*marime)
        img = self._gradient[marime].copy()
        img.setDevicePixelRatio(dpr)
        p = QtGui.QPainter(img)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        if self._strat:
            p.setOpacity(self._opac_strazi)
            self._pune_strat(p, self._strat, dpr, fin)
            p.setOpacity(1)
        s = self.stare
        if s.mod_depozite or not s.plan:
            self._opriri_ecran = []
            self._deseneaza_depozite(p)
        else:
            self._deseneaza_plan(p, dpr, fin)
        self._scara_si_sursa(p)
        p.end()
        img.setDevicePixelRatio(1)      # panourile lucrează în pixeli reali
        return img

    def _pune_strat(self, p, strat, dpr, fin):
        """O imagine desenată pentru altă vedere, mutată și scalată la vederea de acum."""
        v, w, h, variante = strat
        img = variante[fin]
        k = self.vedere.scara / v.scara
        x = (v.x - self.vedere.x) * self.vedere.scara + self.width() / 2 - w * k / 2
        y = (v.y - self.vedere.y) * self.vedere.scara + self.height() / 2 - h * k / 2
        if abs(k - 1) < 1e-4:
            p.drawImage(QtCore.QPointF(round(x * dpr) / dpr, round(y * dpr) / dpr), img)
        else:
            p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
            p.drawImage(QtCore.QRectF(x, y, w * k, h * k), img)

    def _alfa(self, id_zona: str | None) -> float:
        """Zonele nealese se estompează; trecerea dintre două selecții e lină."""
        def f(aleasa):
            return 1.0 if aleasa is None or aleasa == id_zona else 0.22
        return f(self._zona_veche) * (1 - self._selectie) + f(self.stare.zona) * self._selectie

    def _strat_plan(self) -> tuple:
        """Zonele și rutele, ca imagine. Se redesenează după ce harta s-a oprit, nu la fiecare cadru al mișcării."""
        s, v = self.stare, self.vedere
        cheie = (id(s.plan), len(s.plan.zone), tuple(map(id, s.orare.values())), s.zona, self.width(), self.height())
        if self._plan_desenat and self._plan_desenat[0] == cheie:
            vechi = self._plan_desenat[1]
            la_fel = vechi[0] == v
            if la_fel or self._se_misca():
                return vechi
        w, h, dpr = self.width() * MARJA, self.height() * MARJA, self.devicePixelRatioF()
        img = QtGui.QImage(round(w * dpr), round(h * dpr), QtGui.QImage.Format.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(0)
        p = QtGui.QPainter(img)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        p.translate((w - self.width()) / 2, (h - self.height()) / 2)
        self._deseneaza_rute(p)
        p.end()
        self._plan_desenat = cheie, (Vedere(v.x, v.y, v.scara), w, h, _cu_varianta_mica(img, w, h))
        return self._plan_desenat[1]

    def _deseneaza_plan(self, p, dpr, fin):
        s, plan = self.stare, self.stare.plan
        if self._aparitie < 1 or self._selectie < 1:
            self._deseneaza_rute(p)
        else:
            self._pune_strat(p, self._strat_plan(), dpr, fin)
        self._deseneaza_opriri(p, plan, {cid: i for i, z in enumerate(plan.zone) for cid in z.id_comenzi})
        d = plan.depozit
        self._semn_depozit(p, self.pe_ecran(d.lat, d.lon), 1.0)
        for i, z in enumerate(plan.zone):          # curierii, la momentul ales în cronologie
            orar = s.orare.get(z.id)
            if orar and s.secunda is not None:
                self._semn_curier(p, self.pe_ecran(*orar.pozitie(s.secunda)), z.id, culoare_zona(i), self._alfa(z.id))

    def _deseneaza_rute(self, p):
        s, plan, ap = self.stare, self.stare.plan, self._aparitie
        comenzi = {c.id: c for c in plan.comenzi}
        rotund = (Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)

        for i, z in enumerate(plan.zone if not s.orare else ()):     # întinderea zonei, cât nu are încă rută
            contur = _infasuratoare([(q.x(), q.y()) for q in
                                     (self.pe_ecran(comenzi[c].lat, comenzi[c].lon) for c in z.id_comenzi if c in comenzi)])
            if contur:
                cale = QtGui.QPainterPath()
                cale.addPolygon(QtGui.QPolygonF([QtCore.QPointF(*q) for q in contur + contur[:1]]))
                creion = QtGui.QPainterPathStroker(QtGui.QPen(Qt.GlobalColor.black, 46, *rotund))
                p.fillPath(cale.united(creion.createStroke(cale)),
                           cu_alfa(culoare_zona(i), 0.22 * self._alfa(z.id) * min(1, ap * 3)))

        for i in sorted(range(len(plan.zone)), key=lambda i: plan.zone[i].id == s.zona):   # rute; aleasa deasupra
            z = plan.zone[i]
            orar = s.orare.get(z.id)
            if not orar or len(orar.puncte) < 2:
                continue
            capat = orar.lungime * ap
            linie = QtGui.QPolygonF(self._rareste(self.pe_ecran(*pt) for pt, m in zip(orar.puncte, orar.cumul)
                                                 if m <= capat))
            if ap < 1:
                linie.append(self._pe_traseu(orar, capat))
            alfa = self._alfa(z.id)
            p.setPen(QtGui.QPen(cu_alfa("#FFFFFF", alfa), 8.5, *rotund))
            p.drawPolyline(linie)
            p.setPen(QtGui.QPen(cu_alfa(culoare_zona(i), alfa), 4.6, *rotund))
            p.drawPolyline(linie)

    @staticmethod
    def _rareste(puncte) -> list[QtCore.QPointF]:
        """Sare peste punctele aflate la sub 2 px de cel dinainte: nu se văd, dar costă la desenare."""
        r: list[QtCore.QPointF] = []
        ultimul = None
        for q in puncte:
            if ultimul is None or (q - ultimul).manhattanLength() > 2:
                r.append(q)
            ultimul = r[-1]
        return r

    def _pe_traseu(self, orar: Orar, metri: float) -> QtCore.QPointF:
        for (a, b), (m0, m1) in zip(zip(orar.puncte, orar.puncte[1:]), zip(orar.cumul, orar.cumul[1:])):
            if m1 >= metri:
                t = (metri - m0) / (m1 - m0) if m1 > m0 else 0
                return self.pe_ecran(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        return self.pe_ecran(*orar.puncte[-1])

    def _deseneaza_opriri(self, p, plan, zona_de):
        s, ap = self.stare, self._aparitie
        numere, momente = {}, {}
        for orar in s.orare.values():
            for o in orar.opriri:
                numere[o.comanda.id] = o.numar
                momente[o.comanda.id] = o.metri / orar.lungime if orar.lungime else 0
        raza = 9.5 if numere else 6.0
        pozitii = {c.id: self.pe_ecran(c.lat, c.lon) for c in plan.comenzi}
        self._departeaza(list(pozitii.values()), 2 * raza - 1)
        self._opriri_ecran = []
        evidentiata = None
        for k, c in enumerate(plan.comenzi):
            i = zona_de.get(c.id)
            id_zona = plan.zone[i].id if i is not None else None
            pt = pozitii[c.id]
            self._opriri_ecran.append((c.id, id_zona, pt))
            moment = momente.get(c.id, 0.5 * k / max(1, len(plan.comenzi)))
            marime = _iesire_arc((ap - moment * 0.9) / 0.1) if ap < 1 else 1.0
            if marime <= 0.02:
                continue
            element = (c, pt, i, id_zona, numere.get(c.id), marime)
            if c.id == s.oprire:
                evidentiata = element
            else:
                self._oprire(p, element, raza)
        if evidentiata:
            c, pt, *_ = evidentiata
            self._oprire(p, evidentiata, raza + 4)
            self._nume(p, QtCore.QPointF(pt.x(), pt.y() - raza - 24), c.destinatie)

    def _oprire(self, p, element, raza):
        c, pt, i, id_zona, numar, marime = element
        alfa = self._alfa(id_zona)
        r = raza * marime
        p.setPen(QtGui.QPen(cu_alfa("#FFFFFF", alfa), 2))
        p.setBrush(cu_alfa(culoare_zona(i) if i is not None else tema.GRI, alfa))
        p.drawEllipse(pt, r, r)
        if numar and marime > 0.7:
            tema.scrie(p, QtCore.QRectF(pt.x() - 14, pt.y() - 9.5, 28, 20), str(numar), raza + 2, Greutate.DemiBold,
                       cu_alfa("#FFFFFF", alfa), centrat=True)

    @staticmethod
    def _departeaza(puncte: list[QtCore.QPointF], minim: float):
        """Opririle foarte apropiate se împing una pe alta cât să li se vadă numerele."""
        for _ in range(12):
            mutat = False
            for i, a in enumerate(puncte):
                for j in range(i + 1, len(puncte)):
                    b = puncte[j]
                    dx, dy = b.x() - a.x(), b.y() - a.y()
                    if abs(dx) >= minim or abs(dy) >= minim:
                        continue
                    d = math.hypot(dx, dy)
                    if d >= minim:
                        continue
                    if d < 0.01:
                        dx, dy, d = math.cos(i + j), math.sin(i + j), 1.0
                        impins = minim / 2
                    else:
                        impins = (minim - d) / 2 + 0.05
                    ux, uy = dx / d * impins, dy / d * impins
                    a.setX(a.x() - ux); a.setY(a.y() - uy)
                    b.setX(b.x() + ux); b.setY(b.y() + uy)
                    mutat = True
            if not mutat:
                break

    @staticmethod
    def _semn_depozit(p, pt, alfa):
        """Pătrat rotunjit cu acoperiș: se deosebește de opriri și prin formă, nu doar prin culoare."""
        r = QtCore.QRectF(pt.x() - 14, pt.y() - 14, 28, 28)
        p.setPen(QtGui.QPen(cu_alfa("#FFFFFF", alfa), 2.5))
        p.setBrush(cu_alfa(tema.CERNEALA, alfa))
        p.drawRoundedRect(r, 9, 9)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cu_alfa("#FFFFFF", alfa))
        p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(pt.x() + dx, pt.y() + dy) for dx, dy in
                                       ((-7, -0.5), (0, -7), (7, -0.5), (5, -0.5), (5, 6), (-5, 6), (-5, -0.5))]))

    def _semn_curier(self, p, pt, litera, culoare, alfa):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cu_alfa(culoare, 0.25 * alfa))
        p.drawEllipse(pt, 22, 22)
        p.setPen(QtGui.QPen(cu_alfa(culoare, alfa), 3))
        p.setBrush(cu_alfa("#FFFFFF", alfa))
        p.drawEllipse(pt, 13, 13)
        tema.scrie(p, QtCore.QRectF(pt.x() - 13, pt.y() - 11, 26, 23), litera, 15, Greutate.Bold,
                   cu_alfa(tema.CERNEALA, alfa), centrat=True)

    def _nume(self, p, centru, text, greutate=Greutate.DemiBold):
        lat = min(320.0, QtGui.QFontMetricsF(tema.font(13, greutate)).horizontalAdvance(text)) + 22
        r = QtCore.QRectF(centru.x() - lat / 2, centru.y() - 13, lat, 26)
        r.moveLeft(max(8, min(r.left(), self.width() - lat - 8)))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cu_alfa(tema.CERNEALA, 0.93))
        p.drawRoundedRect(r, 13, 13)
        tema.scrie(p, r.adjusted(11, 0, -9, 1), text, 13, greutate, "#FFFFFF")

    def _deseneaza_depozite(self, p):
        s = self.stare
        if s.punct:
            a = self.pe_ecran(*s.punct)
            if s.apropiat:
                b = self.pe_ecran(s.apropiat.lat, s.apropiat.lon)
                for culoare, grosime in (("#FFFFFF", 6), (tema.VERDE, 3)):
                    p.setPen(QtGui.QPen(QtGui.QColor(culoare), grosime, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    p.drawLine(a, b)
            p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), 3))
            p.setBrush(QtGui.QColor(culoare_zona(0)))
            p.drawEllipse(a, 9, 9)
        for d in s.depozite:
            pt = self.pe_ecran(d.lat, d.lon)
            self._semn_depozit(p, pt, 1.0)
            self._nume(p, QtCore.QPointF(pt.x(), pt.y() + 32), d.nume)

    def _scara_si_sursa(self, p):
        """Scara și mențiunea OpenStreetMap (cerută de licență), pe fâșia de sub panouri, în colțurile ferestrei."""
        tinta = 100 / self.vedere.scara
        pas = next((v for v in (50, 100, 200, 500, 1000, 2000, 5000) if v >= tinta * 0.6), 10000)
        lung = pas * self.vedere.scara
        x, y = 22, self.height() - 8
        for culoare, grosime in ((cu_alfa("#EAF7E4", 0.8), 4), (QtGui.QColor(tema.CERNEALA), 1.5)):
            p.setPen(QtGui.QPen(culoare, grosime))
            p.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(*q) for q in
                                            ((x, y - 5), (x, y), (x + lung, y), (x + lung, y - 5))]))
        self._text_pe_harta(p, x + lung + 8, f"{pas // 1000} km" if pas >= 1000 else f"{pas} m")
        self._text_pe_harta(p, self.width() - 22, "© OpenStreetMap", dreapta=True)

    def _text_pe_harta(self, p, x: float, text: str, dreapta: bool = False):
        """Text mic cu contur deschis, ca numele străzilor: se citește și când trece o stradă pe sub el."""
        scris = tema.font(11, Greutate.DemiBold)
        cale = QtGui.QPainterPath()
        cale.addText(x - (QtGui.QFontMetricsF(scris).horizontalAdvance(text) if dreapta else 0), self.height() - 6, scris, text)
        p.strokePath(cale, QtGui.QPen(cu_alfa("#EAF7E4", 0.8), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                      Qt.PenJoinStyle.RoundJoin))
        p.fillPath(cale, QtGui.QColor(tema.CERNEALA))

    # ------------------------------------------------------------ mouse
    def _oprire_la(self, pos):
        apropiate = [(math.hypot(q.x() - pos.x(), q.y() - pos.y()), cid, z) for cid, z, q in self._opriri_ecran]
        d, cid, zona = min(apropiate, default=(99, None, None))
        return (cid, zona) if d < 14 else (None, None)

    def _ruta_la(self, pos):
        cel_mai_bun, aleasa = 8.0, None
        for id_zona, orar in self.stare.orare.items():
            pts = [self.pe_ecran(*q) for q in orar.puncte]
            for a, b in zip(pts, pts[1:]):
                vx, vy = b.x() - a.x(), b.y() - a.y()
                l2 = vx * vx + vy * vy
                t = max(0, min(1, ((pos.x() - a.x()) * vx + (pos.y() - a.y()) * vy) / l2)) if l2 else 0
                d = math.hypot(a.x() + t * vx - pos.x(), a.y() + t * vy - pos.y())
                if d < cel_mai_bun:
                    cel_mai_bun, aleasa = d, id_zona
        return aleasa

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._trage, self._a_tras = event.position(), False
            self._anim_vedere.stop()
            self._zbor = None

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self._trage is not None:
            d = pos - self._trage
            if not self._a_tras and d.manhattanLength() < 5:
                return
            self._a_tras = True
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            v = self.vedere
            self.vedere = self._pe_oras(Vedere(v.x - d.x() / v.scara, v.y - d.y() / v.scara, v.scara))
            self._trage = pos
            self._amanare.start()
            self.redeseneaza()
            return
        cid, _ = self._oprire_la(pos)
        if cid != self.stare.oprire:
            self.oprire_sub_mouse.emit(cid)
        if self.stare.mod_depozite:
            self.setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.setCursor(Qt.CursorShape.PointingHandCursor if cid else Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if self._trage is None:
            return
        self._trage = None
        self.unsetCursor()
        if self._a_tras:
            self._a_tras = False
            self._amanare.start()
            return
        pos = event.position()
        if self.stare.mod_depozite:
            for d in self.stare.depozite:
                if (self.pe_ecran(d.lat, d.lon) - pos).manhattanLength() < 24:
                    self.depozit_apasat.emit(d.id)
                    return
            self.punct_ales.emit(*self.la(pos))
        else:
            _, zona = self._oprire_la(pos)
            self.zona_apasata.emit(zona or self._ruta_la(pos))

    def mouseDoubleClickEvent(self, event):
        self.mareste(1.8, event.position())

    def leaveEvent(self, event):
        if self.stare.oprire:
            self.oprire_sub_mouse.emit(None)

    def wheelEvent(self, event):
        pasi = event.angleDelta().y() / 120
        if pasi:
            self.mareste(1.22 ** pasi, event.position(), animat=False)
        event.accept()
