"""Harta livrărilor.

Două implementări cu aceeași metodă `afiseaza(depozite, plan, zona_activa)`:
- HartaInteractiva: Folium (Leaflet) într-un QWebEngineView, cu fundal OpenStreetMap estompat din CSS;
- HartaDesenata: desenată cu QPainter, funcționează offline. Fundalul ei sunt străzile reale din
  `baza_date/cache_osm.json` (rețeaua OSM salvată de modulul 1), în stilul unei hărți luminoase.
`creeaza_harta()` o alege automat pe cea disponibilă.
"""

from __future__ import annotations

import json
import math
import re
import tempfile
import threading
from html import escape
from pathlib import Path

from . import config
from .componente import ACCENT, TEXT, TEXT_2, Lucrator, font_ui
from .contracte import Depozit, Planificare
from .qt import QtCore, QtGui, QtWebEngineWidgets, QtWidgets as W

Qt = QtCore.Qt
CACHE_OSM = Path(__file__).resolve().parent.parent / "baza_date" / "cache_osm.json"
GRI = "#8e8e93"


def culoare_zona(index: int) -> str:
    return config.CULORI_ZONE[index % len(config.CULORI_ZONE)]


def infasuratoare(puncte: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Înfășurătoarea convexă (monotone chain)."""
    p = sorted(set(puncte))
    if len(p) <= 2:
        return p

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    jos, sus = [], []
    for punct in p:
        while len(jos) >= 2 and cross(jos[-2], jos[-1], punct) <= 0:
            jos.pop()
        jos.append(punct)
    for punct in reversed(p):
        while len(sus) >= 2 and cross(sus[-2], sus[-1], punct) <= 0:
            sus.pop()
        sus.append(punct)
    return jos[:-1] + sus[:-1]


# ------------------------------------------------------------------ străzile OSM

_CATEGORII = {
    "majora": {"primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link", "trunk"},
    "minora": {"residential", "living_street", "unclassified", "service", "road"},
    "alee": {"footway", "path", "pedestrian", "cycleway", "track", "steps", "bridleway"},
}
_strazi: list[tuple[str, list[tuple[float, float]], tuple[float, float, float, float]]] | None = None
_incarcare = threading.Lock()


def strazi_osm() -> list[tuple[str, list[tuple[float, float]], tuple[float, float, float, float]]]:
    """Străzile din cache-ul modulului 1: (categorie, [(lat, lon), ...], (lat_min, lat_max, lon_min, lon_max)).
    Listă goală dacă lipsește cache-ul."""
    global _strazi
    with _incarcare:  # se poate apela din mai multe fire (cele două hărți offline)
        if _strazi is None:
            _strazi = _citeste_strazi()
    return _strazi


def _citeste_strazi():
    rezultat = []
    try:
        date = json.loads(CACHE_OSM.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return rezultat
    for el in date.get("elements", []):
        tip = el.get("tags", {}).get("highway")
        categorie = next((c for c, tipuri in _CATEGORII.items() if tip in tipuri), None)
        if categorie and len(el.get("geometry", [])) >= 2:
            puncte = [(pt["lat"], pt["lon"]) for pt in el["geometry"]]
            lats, lons = [q[0] for q in puncte], [q[1] for q in puncte]
            rezultat.append((categorie, puncte, (min(lats), max(lats), min(lons), max(lons))))
    ordine = {"alee": 0, "minora": 1, "majora": 2}
    rezultat.sort(key=lambda s: ordine[s[0]])
    return rezultat


# ------------------------------------------------------------------ hartă offline

FOND_HARTA = "#f3f2ee"


def _deseneaza_strazi(latime, inaltime, dpr, proiecteaza, m_px, vizibil) -> QtGui.QImage:
    """Străzile OSM într-o imagine. Rulează pe un fir separat (QPainter pe QImage e permis în afara firului UI)."""
    imagine = QtGui.QImage(max(1, int(latime * dpr)), max(1, int(inaltime * dpr)),
                           QtGui.QImage.Format.Format_ARGB32_Premultiplied)
    imagine.setDevicePixelRatio(dpr)
    imagine.fill(QtGui.QColor(FOND_HARTA))
    p = QtGui.QPainter(imagine)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    strazi = strazi_osm()
    if strazi:
        z = min(1.5, max(0.45, 3.2 / max(m_px, 0.1)))  # străzile se subțiază când harta se micșorează
        # Polilinii separate, nu o singură cale uriașă: conturarea cu linii groase e de ~6 ori mai rapidă.
        lat0, lat1, lon0, lon1 = vizibil
        cai = {c: [] for c in _CATEGORII}
        for categorie, puncte, (la0, la1, lo0, lo1) in strazi:
            if la1 < lat0 or la0 > lat1 or lo1 < lon0 or lo0 > lon1:
                continue
            cai[categorie].append(QtGui.QPolygonF([proiecteaza(*pt) for pt in puncte]))
        stil = (  # (categorie, culoare, grosime) în ordinea desenării: întâi marginile, apoi umplerea
            ("alee", "#dbd7cc", 1.1),
            ("minora", "#d3cfc4", 4.2 * z), ("majora", "#c8c2b3", 7.6 * z),
            ("minora", "#ffffff", 2.8 * z), ("majora", "#ffffff", 5.8 * z),
        )
        for categorie, culoare, grosime in stil:
            p.setPen(QtGui.QPen(QtGui.QColor(culoare), grosime, Qt.PenStyle.SolidLine,
                                Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            for linie in cai[categorie]:
                p.drawPolyline(linie)
    else:  # fără cache OSM: un caroiaj discret
        p.setPen(QtGui.QPen(QtGui.QColor("#e6e4de"), 1))
        for x in range(0, int(latime), 48):
            p.drawLine(x, 0, x, int(inaltime))
        for y in range(0, int(inaltime), 48):
            p.drawLine(0, y, int(latime), y)
    p.end()
    return imagine


def _iesire_arc(x: float) -> float:
    """Easing „out back”: depășește puțin ținta și revine, ca un arc."""
    x = max(0.0, min(1.0, x))
    c1 = 1.70158
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def _polilinie_partiala(puncte: list[QtCore.QPointF], fractie: float) -> list[QtCore.QPointF]:
    """Primele `fractie` din lungimea poliliniei (pentru ruta care „se desenează”)."""
    if fractie >= 1 or len(puncte) < 2:
        return puncte
    lungimi = [math.dist((a.x(), a.y()), (b.x(), b.y())) for a, b in zip(puncte, puncte[1:])]
    ramas = sum(lungimi) * max(0.0, fractie)
    rezultat = [puncte[0]]
    for a, b, l in zip(puncte, puncte[1:], lungimi):
        if ramas >= l:
            rezultat.append(b)
            ramas -= l
        else:
            t = ramas / l if l else 0
            rezultat.append(QtCore.QPointF(a.x() + (b.x() - a.x()) * t, a.y() + (b.y() - a.y()) * t))
            break
    return rezultat


class HartaDesenata(W.QWidget):
    ESTE_INTERACTIVA = False

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(300)
        self.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Expanding)
        self.depozite: list[Depozit] = []
        self.plan: Planificare | None = None
        self.zona_activa: str | None = None
        self._zona_veche: str | None = None
        self._cache_fundal: tuple[tuple, QtGui.QPixmap] | None = None
        self._cheie_in_lucru = None
        self._lucrator = None
        self._vizibil = (0.0, 0.0, 0.0, 0.0)
        self._opac_strazi = 1.0
        self._anim_strazi = self._animatie(450, "_opac_strazi")
        self._semnatura = None
        # animații: apariția planului (rute care se desenează, opriri care „sar”) și trecerea între zone
        self._aparitie = 1.0
        self._selectie = 1.0
        self._anim_aparitie = self._animatie(1300, "_aparitie")
        self._anim_selectie = self._animatie(380, "_selectie")

    def _animatie(self, durata, atribut):
        anim = QtCore.QVariantAnimation(self)
        anim.setDuration(durata)
        anim.setEasingCurve(QtCore.QEasingCurve.Type.OutCubic if atribut == "_selectie"
                            else QtCore.QEasingCurve.Type.InOutCubic)
        anim.valueChanged.connect(lambda v: (setattr(self, atribut, float(v)), self.update()))
        return anim

    def afiseaza(self, depozite: list[Depozit], plan: Planificare | None, zona_activa: str | None = None):
        semnatura = (id(plan), tuple((k, id(v)) for k, v in plan.rute.items()), len(plan.zone)) if plan else None
        plan_nou = semnatura != self._semnatura
        if zona_activa != self.zona_activa and not plan_nou:
            self._zona_veche = self.zona_activa
            self._anim_selectie.stop()
            self._anim_selectie.setStartValue(0.0)
            self._anim_selectie.setEndValue(1.0)
            self._anim_selectie.start()
        else:
            self._zona_veche = zona_activa
            self._selectie = 1.0
        self.depozite, self.plan, self.zona_activa = depozite, plan, zona_activa
        if plan_nou and plan is not None and self.isVisible():
            self._anim_aparitie.stop()
            self._anim_aparitie.setStartValue(0.0)
            self._anim_aparitie.setEndValue(1.0)
            self._anim_aparitie.start()
        self._semnatura = semnatura
        self.update()

    # proiecție simplă echirectangulară, suficientă la scara unui oraș
    def _proiectie(self, puncte):
        rect = QtCore.QRectF(self.rect()).adjusted(70, 70, -70, -56)
        if not puncte:
            puncte = [config.CENTRU_HARTA]
        lat0 = sum(p[0] for p in puncte) / len(puncte)
        k = math.cos(math.radians(lat0))
        xs = [p[1] * k for p in puncte]
        ys = [p[0] for p in puncte]
        span = max(max(xs) - min(xs), max(ys) - min(ys), 0.01)
        scara = min(rect.width() / max(max(xs) - min(xs), span * 0.2, 1e-6),
                    rect.height() / max(max(ys) - min(ys), span * 0.2, 1e-6))
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

        def proiecteaza(lat, lon):
            return QtCore.QPointF(rect.center().x() + (lon * k - cx) * scara,
                                  rect.center().y() - (lat - cy) * scara)

        # limitele vizibile ale widget-ului, în grade (pentru a nu desena străzile din afara cadrului)
        x0, x1 = (-rect.center().x()) / scara + cx, (self.width() - rect.center().x()) / scara + cx
        y0, y1 = cy - (self.height() - rect.center().y()) / scara, cy + rect.center().y() / scara
        self._vizibil = (y0, y1, x0 / k, x1 / k)
        metri_per_px = 111_320 / scara
        return proiecteaza, metri_per_px, (round(cx, 7), round(cy, 7), round(scara, 3), k)

    def _fundal(self, proiecteaza, m_px, cheie) -> QtGui.QPixmap | None:
        """Imaginea cu străzi pentru încadrarea curentă. Se desenează pe un fir separat (durează 100–300 ms),
        iar până atunci rămâne imaginea veche (sau doar culoarea de fond, la prima afișare)."""
        dpr = self.devicePixelRatioF()
        cheie = (self.width(), self.height(), dpr, cheie)
        if self._cache_fundal and self._cache_fundal[0] == cheie:
            return self._cache_fundal[1]
        if self._cheie_in_lucru != cheie:
            self._cheie_in_lucru = cheie
            lucrator = Lucrator(_deseneaza_strazi, self.width(), self.height(), dpr, proiecteaza, m_px, self._vizibil)
            lucrator.setAutoDelete(False)
            lucrator.semnale.gata.connect(lambda imagine, c=cheie: self._fundal_gata(c, imagine))
            self._lucrator = lucrator
            QtCore.QThreadPool.globalInstance().start(lucrator)
        return self._cache_fundal[1] if self._cache_fundal else None

    def _fundal_gata(self, cheie, imagine: QtGui.QImage):
        if cheie != self._cheie_in_lucru:
            return  # între timp s-a cerut altă încadrare
        prima_data = self._cache_fundal is None
        self._cache_fundal = (cheie, QtGui.QPixmap.fromImage(imagine))
        if prima_data:  # străzile apar cu un fade-in
            self._anim_strazi.stop()
            self._anim_strazi.setStartValue(0.0)
            self._anim_strazi.setEndValue(1.0)
            self._anim_strazi.start()
        self.update()

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        forma = QtGui.QPainterPath()
        forma.addRoundedRect(QtCore.QRectF(self.rect()), 17, 17)
        p.setClipPath(forma)

        plan = self.plan
        if plan:
            puncte = [(plan.depozit.lat, plan.depozit.lon)] + [(c.lat, c.lon) for c in plan.comenzi]
        else:
            puncte = [(d.lat, d.lon) for d in self.depozite]
        proiecteaza, m_px, cheie = self._proiectie(puncte)
        p.fillRect(self.rect(), QtGui.QColor(FOND_HARTA))
        fundal = self._fundal(proiecteaza, m_px, cheie)
        if fundal is not None:
            p.setOpacity(self._opac_strazi)
            p.drawPixmap(0, 0, fundal)
            p.setOpacity(1.0)
        ocupate: list[QtCore.QRectF] = []  # dreptunghiurile etichetelor deja puse, ca să nu se suprapună

        if plan:
            comenzi = {c.id: c for c in plan.comenzi}
            activa = self.zona_activa

            def factor(id_zona, zona_selectata):
                return 1.0 if not zona_selectata or id_zona == zona_selectata else 0.28

            def alfa(id_zona, normal):  # trecere lină între selecția veche și cea nouă
                t = self._selectie
                return int(normal * (factor(id_zona, self._zona_veche) * (1 - t) + factor(id_zona, activa) * t))

            aparitie = self._aparitie
            p.setOpacity(min(1.0, aparitie * 2.5))

            for i, zona in enumerate(plan.zone):  # zone: pete difuze în culoarea zonei
                hull = infasuratoare([(comenzi[c].lat, comenzi[c].lon) for c in zona.id_comenzi if c in comenzi])
                if not hull:
                    continue
                umplere = QtGui.QColor(culoare_zona(i))
                umplere.setAlpha(alfa(zona.id, 34))
                p.setPen(QtGui.QPen(umplere, 44, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.setBrush(umplere)
                p.drawPolygon(QtGui.QPolygonF([proiecteaza(*h) for h in hull]))
            p.setOpacity(1.0)

            ordine_zone = sorted(range(len(plan.zone)), key=lambda i: plan.zone[i].id == activa)
            for i in ordine_zone:  # rute: zona activă deasupra
                zona = plan.zone[i]
                ruta = plan.rute.get(zona.id)
                if not ruta:
                    continue
                puncte_ruta = _polilinie_partiala([proiecteaza(*pt) for pt in ruta.puncte], aparitie)
                linie = QtGui.QPolygonF(puncte_ruta)
                alb = QtGui.QColor(255, 255, 255, alfa(zona.id, 240))
                culoare = QtGui.QColor(culoare_zona(i))
                culoare.setAlpha(alfa(zona.id, 255))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QtGui.QPen(alb, 8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolyline(linie)
                p.setPen(QtGui.QPen(culoare, 4.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolyline(linie)
                if aparitie < 1:  # „capul” rutei, un punct luminos care o trasează
                    halo = QtGui.QColor(culoare_zona(i))
                    halo.setAlpha(70)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(halo)
                    p.drawEllipse(puncte_ruta[-1], 11, 11)
                    p.setPen(QtGui.QPen(QtGui.QColor("white"), 2.5))
                    p.setBrush(QtGui.QColor(culoare_zona(i)))
                    p.drawEllipse(puncte_ruta[-1], 5.5, 5.5)

            ordine, momente = {}, {}
            for ruta in plan.rute.values():
                ordine.update({cid: n for n, cid in enumerate(ruta.ordine_comenzi, 1)})
                total = len(ruta.ordine_comenzi) + 1
                momente.update({cid: n / total for n, cid in enumerate(ruta.ordine_comenzi, 1)})
            p.setFont(font_ui(10, QtGui.QFont.Weight.Bold))
            for k, c in enumerate(plan.comenzi):  # opriri: numerotate în ordinea livrării când există rută
                # fiecare oprire „sare” pe hartă când ajunge ruta la ea (sau în cascadă, fără rută)
                moment = momente.get(c.id, 0.6 * k / max(1, len(plan.comenzi)))
                scara = _iesire_arc((aparitie - moment) / 0.25)
                if scara <= 0.01:
                    continue
                zona = plan.zona_comenzii(c.id)
                idx = next((i for i, z in enumerate(plan.zone) if z.id == zona), None)
                culoare = QtGui.QColor(culoare_zona(idx) if idx is not None else GRI)
                pt = proiecteaza(c.lat, c.lon)
                estompat = activa and zona != activa
                culoare.setAlpha(max(70, alfa(zona, 255)))
                raza = (9.5 if c.id in ordine else 6) * scara
                p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, max(110, alfa(zona, 255))), 2))
                p.setBrush(culoare)
                p.drawEllipse(pt, raza, raza)
                if c.id in ordine and not estompat and scara > 0.7:
                    p.setPen(QtGui.QColor("white"))
                    p.drawText(QtCore.QRectF(pt.x() - 10, pt.y() - 10, 20, 20), Qt.AlignmentFlag.AlignCenter,
                               str(ordine[c.id]))
                raza = 9.5 if c.id in ordine else 6
                ocupate.append(QtCore.QRectF(pt.x() - raza, pt.y() - raza, 2 * raza, 2 * raza))
            depozite = [plan.depozit]
        else:
            depozite = self.depozite

        for d in depozite:
            ocupate.extend(self._depozit(p, proiecteaza(d.lat, d.lon), d.nume, ocupate))

        if plan:
            comenzi = {c.id: c for c in plan.comenzi}
            p.setOpacity(max(0.0, min(1.0, (self._aparitie - 0.55) / 0.3)) * min(1.0, 0.3 + self._selectie))
            for i, zona in enumerate(plan.zone):  # etichetele zonelor, deasupra grupului, fără suprapuneri
                pts = [proiecteaza(comenzi[c].lat, comenzi[c].lon) for c in zona.id_comenzi if c in comenzi]
                if not pts or (self.zona_activa and zona.id != self.zona_activa):
                    continue
                cx = sum(q.x() for q in pts) / len(pts)
                cy = sum(q.y() for q in pts) / len(pts)
                candidati = [(cx, min(q.y() for q in pts) - 24, 0), (cx, max(q.y() for q in pts) + 24, 0),
                             (min(q.x() for q in pts) - 16, cy, -1), (max(q.x() for q in pts) + 16, cy, 1)]
                ocupate.append(self._eticheta(p, candidati, f"Zona {zona.id} · {len(pts)}",
                                              QtGui.QColor(culoare_zona(i)), ocupate))

        p.setOpacity(1.0)
        self._scara(p, m_px)
        self._atribuire(p)
        if not depozite:
            self._eticheta(p, [(self.width() / 2, self.height() / 2, 0)], "Niciun depozit disponibil",
                           QtGui.QColor(GRI), [])
        p.end()

    # ---- elemente desenate

    def _capsula(self, p, r: QtCore.QRectF):
        """Capsulă de sticlă albă, cu umbră discretă."""
        for extindere, a in ((3, 10), (1.5, 18)):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QtGui.QColor(0, 0, 0, a))
            umbra = r.adjusted(-extindere, -extindere + 2, extindere, extindere + 2)
            p.drawRoundedRect(umbra, umbra.height() / 2, umbra.height() / 2)
        p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0, 22), 1))
        p.setBrush(QtGui.QColor(255, 255, 255, 236))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)

    def _eticheta(self, p, candidati, text, culoare, ocupate) -> QtCore.QRectF:
        """Pune eticheta în prima poziție candidată liberă: (x, y, aliniere), aliniere -1 = la stânga lui x,
        0 = centrată, 1 = la dreapta lui x. Dacă toate se suprapun, rămâne pe prima."""
        p.setFont(font_ui(12, QtGui.QFont.Weight.DemiBold))
        fm = p.fontMetrics()
        latime = fm.horizontalAdvance(text) + 34
        zona_utila = QtCore.QRectF(self.rect()).adjusted(8, 8, -8, -40)
        alese = None
        for x, y, aliniere in candidati:
            r = QtCore.QRectF(0, 0, latime, 26)
            r.moveCenter(QtCore.QPointF(x + aliniere * latime / 2, y))
            if alese is None:
                alese = QtCore.QRectF(r)
            if zona_utila.contains(r) and not any(r.adjusted(-3, -3, 3, 3).intersects(o) for o in ocupate):
                alese = r
                break
        r = alese
        r.moveLeft(max(8, min(r.left(), self.width() - r.width() - 8)))
        r.moveTop(max(8, min(r.top(), self.height() - r.height() - 40)))
        self._capsula(p, r)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(culoare)
        p.drawEllipse(QtCore.QPointF(r.left() + 14, r.center().y()), 4.5, 4.5)
        p.setPen(QtGui.QColor(TEXT))
        p.drawText(r.adjusted(24, 0, -8, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        return r

    def _depozit(self, p, pt, nume, ocupate) -> list[QtCore.QRectF]:
        for raza, a in ((21, 12), (18, 20)):  # umbră moale
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QtGui.QColor(0, 0, 0, a))
            p.drawEllipse(QtCore.QPointF(pt.x(), pt.y() + 2), raza, raza)
        p.setPen(QtGui.QPen(QtGui.QColor("white"), 3))
        p.setBrush(QtGui.QColor(ACCENT))
        p.drawEllipse(pt, 15, 15)
        casa = QtGui.QPolygonF([QtCore.QPointF(pt.x() + dx, pt.y() + dy) for dx, dy in
                                ((-6.5, 0.5), (0, -6), (6.5, 0.5), (4.5, 0.5), (4.5, 6.5), (-4.5, 6.5), (-4.5, 0.5))])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("white"))
        p.drawPolygon(casa)
        marker = QtCore.QRectF(pt.x() - 18, pt.y() - 18, 36, 36)
        candidati = [(pt.x(), pt.y() + 34, 0), (pt.x(), pt.y() - 34, 0), (pt.x() + 24, pt.y(), 1),
                     (pt.x() - 24, pt.y(), -1)]
        eticheta = self._eticheta(p, candidati, nume, QtGui.QColor(ACCENT), ocupate)
        return [marker, eticheta]

    def _scara(self, p, m_px):
        tinta = 110 * m_px
        pas = next(v for v in (50, 100, 200, 500, 1000, 2000, 5000, 10000, 1e9) if v >= tinta * 0.6)
        lungime = pas / m_px
        text = f"{pas / 1000:g} km" if pas >= 1000 else f"{pas:.0f} m"
        p.setFont(font_ui(11, QtGui.QFont.Weight.DemiBold))
        latime = lungime + p.fontMetrics().horizontalAdvance(text) + 34
        r = QtCore.QRectF(12, self.height() - 12 - 26, latime, 26)
        self._capsula(p, r)
        y = r.center().y()
        x = r.left() + 12
        p.setPen(QtGui.QPen(QtGui.QColor(TEXT_2), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QtCore.QPointF(x, y + 3), QtCore.QPointF(x + lungime, y + 3))
        for xx in (x, x + lungime):
            p.drawLine(QtCore.QPointF(xx, y - 2), QtCore.QPointF(xx, y + 3))
        p.setPen(QtGui.QColor(TEXT))
        p.drawText(QtCore.QRectF(x + lungime + 8, r.top(), 80, r.height()),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)

    def _atribuire(self, p):
        if not CACHE_OSM.exists():
            return
        p.setFont(font_ui(10))
        text = "© OpenStreetMap"
        latime = p.fontMetrics().horizontalAdvance(text) + 14
        r = QtCore.QRectF(self.width() - latime - 10, self.height() - 10 - 18, latime, 18)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor(255, 255, 255, 200))
        p.drawRoundedRect(r, 9, 9)
        p.setPen(QtGui.QColor(TEXT_2))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, text)


# --------------------------------------------------------------- hartă interactivă

# Fără `filter` și `backdrop-filter`: Chromium le recalcula la fiecare cadru cât timp harta se mișca
# (tile-urile filtrate și blur-ul de sub fiecare etichetă), iar harta devenea sacadată. Etichetele au în
# schimb o sticlă aproape opacă, care arată la fel pe o hartă deschisă la culoare.
_CSS_HARTA = """
<style>
/* pagina e transparentă, iar harta are colțurile rotunjite ale cardului în care stă */
html, body { background: transparent !important; }
.folium-map { border-radius: 17px; overflow: hidden; background: #f3f2ee; }
/* tile-urile OSM standard, puțin mai calme: transparență ușoară peste fundalul deschis (mai ieftin decât filter) */
.leaflet-tile-pane { opacity: 0.9; }
/* după un clic, Chromium desena un dreptunghi de focus (portocaliu) în jurul zonei, rutei sau opririi apăsate;
   butoanele de zoom (în afara .leaflet-pane) își păstrează focusul pentru tastatură */
.leaflet-pane *:focus, .leaflet-pane *:focus-visible { outline: none !important; }
.leaflet-container { font-family: "Segoe UI Variable", "Segoe UI", -apple-system, sans-serif; }
.leaflet-tooltip, .eticheta-sticla, .leaflet-bar, .leaflet-control-scale-line {
  background: rgba(255,255,255,0.9) !important;
  border: 1px solid rgba(255,255,255,0.9) !important; color: #1d1d1f;
  box-shadow: 0 6px 20px rgba(20,40,30,0.16), inset 0 1px 0 rgba(255,255,255,0.95);
}
.leaflet-tooltip { border-radius: 12px; padding: 8px 12px; font-size: 12px; font-weight: 400; color: #5e5e63;
  line-height: 1.45; }
.leaflet-tooltip b { color: #1d1d1f; font-size: 13px; font-weight: 700; }
.leaflet-tooltip:before { display: none; }
.leaflet-bar { border-radius: 14px !important; overflow: hidden; }
.leaflet-bar a { background: transparent !important; color: #1d1d1f !important; border-bottom-color: rgba(0,0,0,0.08) !important; }
.leaflet-control-scale { margin: 0 0 12px 12px !important; }
.leaflet-control-scale-line { border-radius: 0 0 7px 7px; padding: 2px 8px 1px; font-size: 11px; font-weight: 600;
  line-height: 14px; color: #1d1d1f; border: 2px solid rgba(29,29,31,0.55) !important; border-top: 0 !important;
  box-shadow: 0 4px 12px rgba(20,40,30,0.12); }
/* licența OSM cere mențiunea sursei: o păstrăm, dar mică și discretă */
.leaflet-control-attribution { background: rgba(255,255,255,0.55) !important; border-radius: 8px 0 0 0;
  font-size: 9px !important; line-height: 14px; padding: 0 6px !important; color: #6e6e73 !important; }
.leaflet-control-attribution a { color: #6e6e73 !important; text-decoration: none; }
.leaflet-control-attribution svg { display: none !important; }
.eticheta-sticla { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap;
  border-radius: 13px; padding: 4px 10px; font-size: 12px; font-weight: 600;
  /* stă deasupra celei mai nordice opriri a zonei (marginea de jos la 16 px de centrul ei), deci nu acoperă
     nicio oprire a zonei; decalajul e în transform, fiindcă margin-top pe un inline-flex nu-l mută */
  transform: translate(-50%, calc(-100% - 16px)); }
.eticheta-sticla i { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
.oprire { width: 20px; height: 20px; border-radius: 50%; border: 2px solid #fff; color: #fff;
  font: 700 10px/20px "Segoe UI", sans-serif; text-align: center; box-shadow: 0 2px 6px rgba(0,0,0,0.25); }
.depozit { width: 30px; height: 30px; border-radius: 50%; background: #1f7a36; border: 3px solid #fff;
  box-shadow: 0 4px 14px rgba(0,0,0,0.28); display: flex; align-items: center; justify-content: center; }
</style>
"""
# Animațiile de apariție (doar la un plan nou, nu la fiecare selecție de zonă): rutele se trasează,
# opririle „sar” pe hartă în ordinea livrării, etichetele apar la final.
_CSS_ANIMATII = """
<style>
@keyframes traseaza { to { stroke-dashoffset: 0; } }
@keyframes sare { 0% { transform: scale(0); opacity: 0; } 65% { transform: scale(1.18); opacity: 1; }
                  100% { transform: scale(1); opacity: 1; } }
@keyframes apare { from { opacity: 0; } to { opacity: 1; } }
path.leaflet-interactive { stroke-dasharray: 2600; stroke-dashoffset: 2600;
  animation: traseaza 1.8s cubic-bezier(.65,0,.35,1) .2s forwards; }
.oprire, .depozit { animation: sare .55s cubic-bezier(.34,1.56,.64,1) both; }
.eticheta-sticla { animation: apare .5s ease 1.6s both; }
</style>
"""
_CASA_SVG = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" '
             'stroke-linecap="round" stroke-linejoin="round"><path d="M3 10l9-7 9 7v11H3z M9 21v-7h6v7"/></svg>')


def _km(metri: float) -> str:
    return f"{metri / 1000:.1f} km".replace(".", ",")


def _min(secunde: float) -> str:
    return f"{round(secunde / 60)} min"


class HartaInteractiva(W.QWidget):
    ESTE_INTERACTIVA = True

    def __init__(self):
        super().__init__()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.view = QtWebEngineWidgets.QWebEngineView()
        self.view.setMinimumHeight(300)
        # Fișierul HTML e local, dar Leaflet și tile-urile vin de pe internet.
        atribut = self.view.settings().WebAttribute.LocalContentCanAccessRemoteUrls
        self.view.settings().setAttribute(atribut, True)
        # fundal transparent: colțurile rotunjite din CSS lasă să se vadă sticla cardului, nu un pătrat alb
        self.view.page().setBackgroundColor(QtGui.QColor(0, 0, 0, 0))
        layout.addWidget(self.view)
        self._fisier = Path(tempfile.gettempdir()) / "ecoroute_harta.html"

        self._cheie = None

    @staticmethod
    def _cheie_plan(depozite, plan):
        """Ce se vede pe hartă, în afară de zona evidențiată. Aceeași cheie = nu reîncărcăm pagina."""
        if plan is None:
            return ("fara plan", tuple(d.id for d in depozite))
        return (id(plan), plan.depozit.id, tuple((z.id, tuple(z.id_comenzi)) for z in plan.zone),
                tuple((k, id(r)) for k, r in plan.rute.items()), tuple((c.id, c.stare) for c in plan.comenzi))

    def afiseaza(self, depozite: list[Depozit], plan: Planificare | None, zona_activa: str | None = None):
        cheie = self._cheie_plan(depozite, plan)
        if cheie == self._cheie:
            # același plan, altă zonă evidențiată: schimbăm doar stilul în pagina deja încărcată
            # (fără să reîncărcăm Leaflet și tile-urile, deci fără sacadare)
            self.view.page().runJavaScript(f"evidentiaza({json.dumps(_clasa_zona(zona_activa))});")
            return
        self._cheie = cheie
        self._fisier.write_text(genereaza_html(depozite, plan, zona_activa), encoding="utf-8")
        self.view.setUrl(QtCore.QUrl.fromLocalFile(str(self._fisier)))


def _clasa_zona(id_zona) -> str | None:
    """Clasa CSS a elementelor unei zone (id-ul curățat de caractere care nu merg în CSS)."""
    return None if id_zona is None else "z-" + re.sub(r"[^A-Za-z0-9_-]", "_", str(id_zona))


def genereaza_html(depozite: list[Depozit], plan: Planificare | None, zona_activa: str | None = None) -> str:
    """Pagina Folium cu depozitele, zonele, rutele și opririle numerotate."""
    import folium

    harta = folium.Map(location=config.CENTRU_HARTA, zoom_start=config.ZOOM_HARTA,
                       tiles="OpenStreetMap", control_scale=False)
    # scara: doar în metri (fără picioare), mică, în colțul din stânga jos
    harta.get_root().script.add_child(folium.Element(
        f"window.addEventListener('load', () => L.control.scale({{metric: true, imperial: false, maxWidth: 110, "
        f"position: 'bottomleft'}}).addTo({harta.get_name()}));"))
    # fără „Leaflet |” în fața mențiunii OSM
    # (scriptul rulează înaintea creării hărții, deci așteptăm încărcarea paginii)
    harta.get_root().script.add_child(folium.Element(
        f"window.addEventListener('load', () => {harta.get_name()}.attributionControl.setPrefix(false));"))
    harta.get_root().header.add_child(folium.Element(_CSS_HARTA))
    if zona_activa is None:
        harta.get_root().header.add_child(folium.Element(_CSS_ANIMATII))
    limite = []

    def opacitate(id_zona, normal):   # evidențierea unei zone se face din CSS (evidentiaza), nu aici
        return normal

    # Evidențierea unei zone: celelalte elemente (marcate „zz”) se estompează, etichetele lor dispar.
    harta.get_root().header.add_child(folium.Element('<style id="evidentiere"></style>'))
    harta.get_root().script.add_child(folium.Element(
        "function evidentiaza(z) { const s = document.getElementById('evidentiere'); "
        "s.textContent = z ? `.zz:not(.${z}){opacity:.25 !important;transition:opacity .25s}"
        " .eticheta-sticla.zz:not(.${z}){display:none}` : ''; }"
        f"window.addEventListener('load', () => evidentiaza({json.dumps(_clasa_zona(zona_activa))}));"))

    if plan:
        comenzi = {c.id: c for c in plan.comenzi}
        ordine = {}
        for ruta in plan.rute.values():
            ordine.update({cid: n for n, cid in enumerate(ruta.ordine_comenzi, 1)})
        for i, zona in enumerate(plan.zone):
            culoare = culoare_zona(i)
            hull = infasuratoare([(comenzi[c].lat, comenzi[c].lon) for c in zona.id_comenzi if c in comenzi])
            if len(hull) >= 3:
                folium.Polygon(hull, color=culoare, weight=0, fill=True, fill_opacity=opacitate(zona.id, 0.14),
                               class_name=f"zz {_clasa_zona(zona.id)}",
                               # fără tooltip: suprafața e mare și îl deschidea oriunde treceai cu mouse-ul
                               interactive=False).add_to(harta)
            ruta = plan.rute.get(zona.id)
            if ruta:
                folium.PolyLine(ruta.puncte, color="white", weight=8, opacity=opacitate(zona.id, 0.95),
                                class_name=f"zz {_clasa_zona(zona.id)}").add_to(harta)
                folium.PolyLine(ruta.puncte, color=culoare, weight=4.5, opacity=opacitate(zona.id, 1.0),
                                class_name=f"zz {_clasa_zona(zona.id)}",
                                tooltip=f"<b>Ruta zonei {escape(zona.id)}</b><br>{_km(ruta.distanta_m)} · "
                                        f"{_min(ruta.durata_s)} · urcare +{ruta.urcare_m:.0f} m").add_to(harta)
            if hull:
                top = max(hull, key=lambda h: h[0])
                folium.Marker(top, z_index_offset=2000, icon=folium.DivIcon(
                    html=f'<div class="eticheta-sticla zz {_clasa_zona(zona.id)}"><i style="background:{culoare}"></i>'
                         f'Zona {escape(zona.id)} · {len(zona.id_comenzi)}</div>',
                    icon_size=(0, 0))).add_to(harta)
        for c in plan.comenzi:
            zona = plan.zona_comenzii(c.id)
            idx = next((i for i, z in enumerate(plan.zone) if z.id == zona), None)
            culoare = culoare_zona(idx) if idx is not None else GRI
            detaliu = (f"Zona {escape(str(zona))} · oprirea {ordine[c.id]}" if c.id in ordine
                       else f"Zona {escape(str(zona))} · fără rută" if zona else "Negrupată încă")
            tooltip = f"<b>#{escape(str(c.id))}</b> · {escape(str(c.destinatie))}<br>{detaliu}"
            stil = f"opacity:{opacitate(zona, 1.0)}"
            if c.id in ordine:
                ruta = plan.rute.get(zona)
                intarziere = 0.25 + 1.6 * ordine[c.id] / (len(ruta.ordine_comenzi) + 1) if ruta else 0.3
                folium.Marker((c.lat, c.lon), tooltip=tooltip, icon=folium.DivIcon(
                    html=f'<div class="oprire zz {_clasa_zona(zona)}" '
                         f'style="background:{culoare};{stil};animation-delay:{intarziere:.2f}s">'
                         f'{ordine[c.id]}</div>',
                    icon_size=(24, 24), icon_anchor=(12, 12))).add_to(harta)
            else:
                folium.CircleMarker((c.lat, c.lon), radius=6, color="white", weight=2, fill=True,
                                    fill_color=culoare, fill_opacity=opacitate(zona, 1.0), tooltip=tooltip,
                                    class_name=f"zz {_clasa_zona(zona)}" if zona else "").add_to(harta)
            limite.append((c.lat, c.lon))
        depozite = [plan.depozit]
    for d in depozite:
        folium.Marker((d.lat, d.lon), tooltip=f"<b>{escape(d.nume)}</b><br>Depozit · de aici pleacă curierii",
                      z_index_offset=1000, icon=folium.DivIcon(
            html=f'<div class="depozit">{_CASA_SVG}</div>', icon_size=(36, 36), icon_anchor=(18, 18))).add_to(harta)
        limite.append((d.lat, d.lon))
    if limite:
        # Încadrăm după ce Leaflet cunoaște dimensiunea reală a ferestrei și la fiecare redimensionare.
        lats = [p[0] for p in limite]
        lons = [p[1] for p in limite]
        limite_js = f"[[{min(lats)}, {min(lons)}], [{max(lats)}, {max(lons)}]]"
        m = harta.get_name()
        harta.get_root().script.add_child(folium.Element(
            f"function incadreaza() {{ {m}.invalidateSize(); "
            f"{m}.fitBounds({limite_js}, {{padding: [50, 50], maxZoom: 16}}); }}"
            "setTimeout(incadreaza, 150); window.addEventListener('resize', incadreaza);"))
    return harta.get_root().render()


def creeaza_harta() -> W.QWidget:
    if QtWebEngineWidgets is not None:
        try:
            import folium  # noqa: F401
            return HartaInteractiva()
        except ImportError:
            pass
    return HartaDesenata()
