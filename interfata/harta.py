"""Harta livrărilor.

Două implementări cu aceeași metodă `afiseaza(depozite, plan)`:
- HartaInteractiva: Folium (Leaflet) într-un QWebEngineView, cu fundal OpenStreetMap;
- HartaDesenata: desenată cu QPainter, funcționează offline și fără dependențe în plus.
`creeaza_harta()` o alege automat pe cea disponibilă.
"""

from __future__ import annotations

import math
import tempfile
from pathlib import Path

from . import config
from .contracte import Depozit, Planificare
from .qt import QtCore, QtGui, QtSvg, QtWebEngineWidgets, QtWidgets as W

ASSETS = Path(__file__).parent / "assets"
Qt = QtCore.Qt
VERDE = "#2f9e44"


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


# ------------------------------------------------------------------ hartă offline


class HartaDesenata(W.QWidget):
    ESTE_INTERACTIVA = False

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(300)
        self.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Expanding)
        self.fundal = QtSvg.QSvgRenderer(str(ASSETS / "harta.svg"))
        self.depozite: list[Depozit] = []
        self.plan: Planificare | None = None

    def afiseaza(self, depozite: list[Depozit], plan: Planificare | None):
        self.depozite, self.plan = depozite, plan
        self.update()

    # proiecție simplă echirectangulară, suficientă la scara unui oraș
    def _proiectie(self, puncte):
        rect = QtCore.QRectF(self.rect()).adjusted(56, 56, -56, -44)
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

        metri_per_px = 111_320 / scara
        return proiecteaza, metri_per_px

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        forma = QtGui.QPainterPath()
        forma.addRoundedRect(QtCore.QRectF(self.rect()), 14, 14)
        p.setClipPath(forma)

        size = self.fundal.viewBoxF().size()
        size.scale(QtCore.QSizeF(self.size()), Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        r = QtCore.QRectF(QtCore.QPointF(), size)
        r.moveCenter(QtCore.QRectF(self.rect()).center())
        p.setOpacity(0.75)
        self.fundal.render(p, r)
        p.setOpacity(1)

        plan = self.plan
        if plan:
            puncte = [(plan.depozit.lat, plan.depozit.lon)] + [(c.lat, c.lon) for c in plan.comenzi]
        else:
            puncte = [(d.lat, d.lon) for d in self.depozite]
        proiecteaza, m_px = self._proiectie(puncte)

        if plan:
            comenzi = {c.id: c for c in plan.comenzi}
            # zone
            for i, zona in enumerate(plan.zone):
                culoare = QtGui.QColor(culoare_zona(i))
                hull = infasuratoare([(comenzi[c].lat, comenzi[c].lon) for c in zona.id_comenzi if c in comenzi])
                if not hull:
                    continue
                poligon = QtGui.QPolygonF([proiecteaza(*h) for h in hull])
                umplere = QtGui.QColor(culoare)
                umplere.setAlpha(38)
                p.setPen(QtGui.QPen(umplere, 46, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.setBrush(umplere)
                p.drawPolygon(poligon)
            # rute
            for i, zona in enumerate(plan.zone):
                ruta = plan.rute.get(zona.id)
                if not ruta:
                    continue
                linie = QtGui.QPolygonF([proiecteaza(*pt) for pt in ruta.puncte])
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QtGui.QPen(QtGui.QColor("white"), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolyline(linie)
                p.setPen(QtGui.QPen(QtGui.QColor(culoare_zona(i)), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolyline(linie)
            # comenzi
            for c in plan.comenzi:
                zona = plan.zona_comenzii(c.id)
                idx = next((i for i, z in enumerate(plan.zone) if z.id == zona), None)
                culoare = QtGui.QColor(culoare_zona(idx) if idx is not None else "#7b8a80")
                p.setPen(QtGui.QPen(QtGui.QColor("white"), 2))
                p.setBrush(culoare)
                p.drawEllipse(proiecteaza(c.lat, c.lon), 6.5, 6.5)
            # etichete zone
            font = p.font()
            font.setPointSizeF(9.5)
            font.setBold(True)
            p.setFont(font)
            for i, zona in enumerate(plan.zone):
                pts = [proiecteaza(comenzi[c].lat, comenzi[c].lon) for c in zona.id_comenzi if c in comenzi]
                if not pts:
                    continue
                centru = QtCore.QPointF(sum(q.x() for q in pts) / len(pts), min(q.y() for q in pts) - 26)
                self._pastila(p, centru, f"Zona {zona.id} · {len(pts)}", QtGui.QColor(culoare_zona(i)))
            depozite = [plan.depozit]
        else:
            depozite = self.depozite

        for d in depozite:
            self._depozit(p, proiecteaza(d.lat, d.lon), d.nume)

        self._scara(p, m_px)
        if not depozite:
            self._pastila(p, QtCore.QPointF(self.width() / 2, self.height() / 2),
                          "Niciun depozit disponibil", QtGui.QColor("#5b6d61"))
        p.end()

    def _pastila(self, p, centru, text, culoare):
        fm = p.fontMetrics()
        r = QtCore.QRectF(0, 0, fm.horizontalAdvance(text) + 20, fm.height() + 8)
        r.moveCenter(centru)
        p.setPen(QtGui.QPen(culoare, 1.2))
        p.setBrush(QtGui.QColor(255, 255, 255, 235))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.setPen(culoare.darker(130))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, text)

    def _depozit(self, p, pt, nume):
        p.setPen(QtGui.QPen(QtGui.QColor("white"), 2.5))
        p.setBrush(QtGui.QColor(VERDE))
        p.drawEllipse(pt, 13, 13)
        casa = QtGui.QPolygonF([QtCore.QPointF(pt.x() + dx, pt.y() + dy) for dx, dy in
                                ((-6, 0), (0, -6), (6, 0), (4, 0), (4, 6), (-4, 6), (-4, 0))])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor("white"))
        p.drawPolygon(casa)
        font = p.font()
        font.setPointSizeF(9)
        font.setBold(True)
        p.setFont(font)
        fm = p.fontMetrics()
        r = QtCore.QRectF(0, 0, fm.horizontalAdvance(nume) + 18, fm.height() + 8)
        r.moveCenter(QtCore.QPointF(pt.x(), pt.y() + 29))
        p.setBrush(QtGui.QColor("#24733a"))
        p.drawRoundedRect(r, 7, 7)
        p.setPen(QtGui.QColor("white"))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, nume)

    def _scara(self, p, m_px):
        tinta = 120 * m_px
        pas = next(v for v in (100, 200, 500, 1000, 2000, 5000, 10000, 1e9) if v >= tinta * 0.6)
        lungime = pas / m_px
        x, y = 22, self.height() - 22
        p.setPen(QtGui.QPen(QtGui.QColor("#3c4d42"), 1.5))
        p.drawLine(QtCore.QPointF(x, y), QtCore.QPointF(x + lungime, y))
        for xx in (x, x + lungime):
            p.drawLine(QtCore.QPointF(xx, y - 4), QtCore.QPointF(xx, y))
        font = p.font()
        font.setPointSizeF(8)
        font.setBold(False)
        p.setFont(font)
        p.drawText(QtCore.QPointF(x + lungime + 6, y + 4), f"{pas / 1000:g} km" if pas >= 1000 else f"{pas:.0f} m")


# --------------------------------------------------------------- hartă interactivă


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
        layout.addWidget(self.view)
        self._fisier = Path(tempfile.gettempdir()) / "ecoroute_harta.html"

    def afiseaza(self, depozite: list[Depozit], plan: Planificare | None):
        import folium

        harta = folium.Map(location=config.CENTRU_HARTA, zoom_start=config.ZOOM_HARTA,
                           tiles="OpenStreetMap",
                           control_scale=True)
        limite = []
        if plan:
            comenzi = {c.id: c for c in plan.comenzi}
            for i, zona in enumerate(plan.zone):
                culoare = culoare_zona(i)
                hull = infasuratoare([(comenzi[c].lat, comenzi[c].lon) for c in zona.id_comenzi if c in comenzi])
                if len(hull) >= 3:
                    folium.Polygon(hull, color=culoare, weight=1, fill=True, fill_opacity=0.12,
                                   tooltip=f"Zona {zona.id} · {len(zona.id_comenzi)} comenzi").add_to(harta)
                ruta = plan.rute.get(zona.id)
                if ruta:
                    folium.PolyLine(ruta.puncte, color="white", weight=8, opacity=0.9).add_to(harta)
                    folium.PolyLine(ruta.puncte, color=culoare, weight=5,
                                    tooltip=f"Ruta zonei {zona.id}").add_to(harta)
            for c in plan.comenzi:
                zona = plan.zona_comenzii(c.id)
                idx = next((i for i, z in enumerate(plan.zone) if z.id == zona), None)
                folium.CircleMarker((c.lat, c.lon), radius=7, color="white", weight=2, fill=True,
                                    fill_color=culoare_zona(idx) if idx is not None else "#7b8a80", fill_opacity=1,
                                    tooltip=f"#{c.id} · {c.destinatie}" + (f" · Zona {zona}" if zona else "")).add_to(harta)
                limite.append((c.lat, c.lon))
            depozite = [plan.depozit]
        for d in depozite:
            folium.Marker((d.lat, d.lon), tooltip=d.nume,
                          icon=folium.Icon(color="green", icon="home", prefix="fa")).add_to(harta)
            limite.append((d.lat, d.lon))
        if limite:
            # Încadrăm după ce Leaflet cunoaște dimensiunea reală a ferestrei și la fiecare redimensionare.
            lats = [p[0] for p in limite]
            lons = [p[1] for p in limite]
            limite_js = f"[[{min(lats)}, {min(lons)}], [{max(lats)}, {max(lons)}]]"
            m = harta.get_name()
            harta.get_root().script.add_child(folium.Element(
                f"function incadreaza() {{ {m}.invalidateSize(); "
                f"{m}.fitBounds({limite_js}, {{padding: [40, 40], maxZoom: 16}}); }}"
                "setTimeout(incadreaza, 150); window.addEventListener('resize', incadreaza);"))
        harta.save(str(self._fisier))
        self.view.setUrl(QtCore.QUrl.fromLocalFile(str(self._fisier)))


def creeaza_harta() -> W.QWidget:
    if QtWebEngineWidgets is not None:
        try:
            import folium  # noqa: F401
            return HartaInteractiva()
        except ImportError:
            pass
    return HartaDesenata()
