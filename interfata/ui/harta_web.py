"""Al doilea strat de hartă: Folium (Leaflet + OpenStreetMap) într-un QWebEngineView.

Are aceleași metode ca `Harta`, deci fereastra le folosește la fel. Pagina anunță ce se întâmplă în ea
prin titlul documentului („cadru|7”, „zona|A|8”), cel mai simplu canal dintre JavaScript și Qt. După
fiecare mișcare, imaginea paginii devine cadrul din care panourile își fac sticla.
"""

from __future__ import annotations

import json
import re
import tempfile
from html import escape
from pathlib import Path

from .. import config
from ..contracte import Planificare
from ..export import format_durata, format_km
from ..qt import QtCore, QtGui, QtWebEngineWidgets, QtWidgets as W, Signal
from . import tema
from .harta import StareHarta
from .sticla import Scena
from .tema import culoare_zona

_CSS = """
<style>
html, body { background: #B4E3B4; }
.folium-map { background: linear-gradient(118deg, #EAF7D2, #B4E3B4 38%, #6CC79A 72%, #2E9C78) !important; }
/* Dalele OSM stau semitransparente peste gradientul verde. `filter` ar arăta mai bine, dar Chromium îl
   recalculează la fiecare cadru și harta devine sacadată. */
.leaflet-tile-pane { opacity: .66; }
.leaflet-pane *:focus { outline: none !important; }
.leaflet-container { font-family: Bahnschrift, "DIN Alternate", "Segoe UI", sans-serif; }
.leaflet-tooltip { background: #07301F; color: #fff; border: 0; border-radius: 13px; padding: 5px 11px;
  font-size: 13px; font-weight: 600; box-shadow: none; }
.leaflet-tooltip:before { display: none; }
.leaflet-control-attribution { background: none !important; font-size: 11px !important; color: #07301F !important; }
.leaflet-control-attribution a { color: #07301F !important; text-decoration: none; }
.leaflet-control-attribution svg { display: none !important; }
.oprire { box-sizing: border-box; width: 23px; height: 23px; border-radius: 50%; border: 2px solid #fff; color: #fff;
  font-weight: 600; font-size: 12px; line-height: 20px; text-align: center; }
.oprire.mica { width: 14px; height: 14px; margin: 4px; }
.oprire.aleasa { transform: scale(1.35); }
.depozit { box-sizing: border-box; width: 31px; height: 31px; border-radius: 10px; border: 2.5px solid #fff;
  background: #07301F; display: flex; align-items: center; justify-content: center; }
.curier { box-sizing: border-box; width: 28px; height: 28px; border-radius: 50%; background: #fff; color: #07301F;
  border: 3px solid; font-weight: 700; font-size: 15px; line-height: 22px; text-align: center; }
.punct { box-sizing: border-box; width: 20px; height: 20px; border-radius: 50%; border: 3px solid #fff; }
</style>
<style id="evidentiere"></style>
"""

# HARTA = variabila Leaflet generată de Folium, LIMITE = [[lat, lon], [lat, lon]], MARGINI = [st, sus, dr, jos] în px
_JS = """
let _nr = 0, _curieri = [];
function anunta(t) { document.title = t + '|' + (++_nr); }
function incadreaza(limite) {
  const [st, sus, dr, jos] = MARGINI;
  HARTA.fitBounds(limite || LIMITE, {paddingTopLeft: [st + 34, sus + 34], paddingBottomRight: [dr + 34, jos + 34], maxZoom: 16});
}
function evidentiaza(z) {
  document.getElementById('evidentiere').textContent =
    z ? `.zz:not(.${z}) { opacity: .2 !important; }` : '';
}
function oprire(id) {
  document.querySelectorAll('.oprire.aleasa').forEach(e => e.classList.remove('aleasa'));
  if (id) document.getElementById(id)?.classList.add('aleasa');
}
function curieri(lista) {
  _curieri.forEach(m => m.remove());
  _curieri = lista.map(c => L.marker([c[0], c[1]], {interactive: false, zIndexOffset: 5000, icon: L.divIcon({
    className: '', iconSize: [28, 28], html: `<div class="curier" style="border-color:${c[3]}">${c[2]}</div>`})}).addTo(HARTA));
}
window.addEventListener('load', () => {
  HARTA.attributionControl.setPrefix(false);
  HARTA.zoomControl && HARTA.zoomControl.remove();
  HARTA.invalidateSize();
  incadreaza();
  HARTA.on('moveend zoomend', () => anunta('cadru'));
  HARTA.eachLayer(s => { if (s instanceof L.TileLayer) s.on('load', () => anunta('cadru')); });
  HARTA.on('click', e => anunta(`clic|${e.latlng.lat}|${e.latlng.lng}`));
  document.addEventListener('click', e => {
    const el = e.target.closest('.zz');
    if (el) { e.stopPropagation(); anunta('zona|' + [...el.classList].find(c => c.startsWith('z-'))); }
  }, true);
  window.addEventListener('resize', () => { HARTA.invalidateSize(); });
  anunta('cadru');
});
"""
_CASA = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="#fff"><path d="M1 7.5L8 1l7 6.5h-2V14H3V7.5z"/></svg>')


def disponibila() -> bool:
    if QtWebEngineWidgets is None:
        return False
    try:
        import folium  # noqa: F401
    except ImportError:
        return False
    return True


def _clasa(id_zona) -> str:
    """Clasa CSS a unei zone (id-ul fără caracterele care nu merg în CSS)."""
    return "z-" + re.sub(r"[^A-Za-z0-9_-]", "_", str(id_zona))


def genereaza_html(stare: StareHarta, margini=(0, 0, 0, 0)) -> str:
    """Pagina Folium cu depozitele, rutele și opririle numerotate."""
    import folium

    harta = folium.Map(location=config.CENTRU_HARTA, zoom_start=config.ZOOM_HARTA, tiles="OpenStreetMap",
                       zoom_control=False)
    harta.get_root().header.add_child(folium.Element(_CSS))
    limite: list[tuple[float, float]] = []
    plan = None if stare.mod_depozite else stare.plan

    def semn(punct, html, latura, ajutor=None, z=0):
        folium.Marker(punct, tooltip=ajutor, z_index_offset=z, icon=folium.DivIcon(
            html=html, icon_size=(latura, latura), icon_anchor=(latura // 2, latura // 2), class_name="")).add_to(harta)

    if plan:
        comenzi = {c.id: c for c in plan.comenzi}
        numere = {o.comanda.id: o.numar for orar in stare.orare.values() for o in orar.opriri}
        fara_zona = set(comenzi)
        for i, zona in enumerate(plan.zone):
            culoare, clasa = culoare_zona(i), f"zz {_clasa(zona.id)}"
            ruta = plan.rute.get(zona.id)
            if ruta and len(ruta.puncte) > 1:
                ajutor = f"Zona {escape(zona.id)}: {format_km(ruta.distanta_m)}, {format_durata(ruta.durata_s)}"
                folium.PolyLine(ruta.puncte, color="white", weight=8.5, opacity=1, class_name=clasa).add_to(harta)
                folium.PolyLine(ruta.puncte, color=culoare, weight=4.6, opacity=1, class_name=clasa,
                                tooltip=ajutor).add_to(harta)
                limite += ruta.puncte
            for cid in zona.id_comenzi:
                c = comenzi.get(cid)
                if not c:
                    continue
                fara_zona.discard(cid)
                nr = numere.get(cid)
                semn((c.lat, c.lon), f'<div id="o-{escape(str(cid))}" class="oprire {"" if nr else "mica"} {clasa}" '
                                     f'style="background:{culoare}">{nr or ""}</div>', 23, escape(c.destinatie))
        for cid in fara_zona:
            c = comenzi[cid]
            semn((c.lat, c.lon), f'<div class="oprire mica" style="background:{tema.GRI}"></div>', 23, escape(c.destinatie))
        limite += [(c.lat, c.lon) for c in plan.comenzi]
        depozite = [plan.depozit]
    else:
        depozite = stare.depozite
        if stare.punct:
            if stare.apropiat:
                folium.PolyLine([stare.punct, (stare.apropiat.lat, stare.apropiat.lon)], color=tema.VERDE, weight=3).add_to(harta)
            semn(stare.punct, f'<div class="punct" style="background:{culoare_zona(0)}"></div>', 20)
            limite.append(stare.punct)
    for d in depozite:
        semn((d.lat, d.lon), f'<div class="depozit">{_CASA}</div>', 31, escape(d.nume), 1000)
        limite.append((d.lat, d.lon))
    limite = limite or [config.CENTRU_HARTA]
    lats, lons = [q[0] for q in limite], [q[1] for q in limite]
    js = (_JS.replace("HARTA", harta.get_name()).replace("MARGINI", json.dumps(list(margini)))
          .replace("LIMITE", json.dumps([[min(lats), min(lons)], [max(lats), max(lons)]])))
    harta.get_root().script.add_child(folium.Element(js))
    return harta.get_root().render()


class HartaWeb(W.QWidget):
    zona_apasata = Signal(object)
    punct_ales = Signal(float, float)

    def __init__(self, scena: Scena):
        super().__init__(scena)
        self.scena = scena
        self.stare = StareHarta()
        self.margini = QtCore.QMargins()
        self._cheie = None
        self._gata = False
        self._fisier = Path(tempfile.gettempdir()) / "ecoroute_harta.html"
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.view = QtWebEngineWidgets.QWebEngineView()
        # fișierul e local, dar Leaflet și dalele hărții vin de pe internet
        setari = self.view.settings()
        setari.setAttribute(setari.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        self.view.page().setBackgroundColor(QtGui.QColor("#B4E3B4"))
        self.view.titleChanged.connect(self._mesaj)
        self.view.loadFinished.connect(self._incarcat)
        layout.addWidget(self.view)
        self._fotografie = QtCore.QTimer(self, singleShot=True, interval=140, timeout=self._fotografiaza)

    def _js(self, cod: str):
        if self._gata:
            self.view.page().runJavaScript(cod)

    def arata(self, stare: StareHarta, plan_nou: bool = False):
        self.stare = stare
        if not self.isVisible():
            return
        plan = stare.plan
        cheie = (stare.mod_depozite, tuple(d.id for d in stare.depozite), stare.punct,
                 None if plan is None else (plan.depozit.id, tuple(z.id_comenzi for z in plan.zone),
                                            tuple(map(id, stare.orare.values()))))
        if cheie != self._cheie:
            self._cheie, self._gata = cheie, False
            m = self.margini
            self._fisier.write_text(genereaza_html(stare, (m.left(), m.top(), m.right(), m.bottom())), encoding="utf-8")
            self.view.setUrl(QtCore.QUrl.fromLocalFile(str(self._fisier)))
        else:
            self._aplica()

    def _incarcat(self, _bine):
        self._gata = True
        self._aplica()
        self._fotografie.start()

    def _aplica(self):
        """Ce se schimbă des (zona aleasă, oprirea, curierii) se face din JavaScript, fără reîncărcare."""
        s: StareHarta = self.stare
        self._js(f"evidentiaza({json.dumps(_clasa(s.zona) if s.zona else None)});"
                 f"oprire({json.dumps('o-' + str(s.oprire) if s.oprire else None)});")
        lista = []
        if s.plan and s.secunda is not None and not s.mod_depozite:
            for i, z in enumerate(s.plan.zone):
                if z.id in s.orare and s.zona in (None, z.id):
                    lista.append([*s.orare[z.id].pozitie(s.secunda), z.id, culoare_zona(i)])
        self._js(f"curieri({json.dumps(lista)});")

    def incadreaza(self, animat: bool = True):
        s = self.stare
        puncte = s.orare[s.zona].puncte if s.zona in s.orare else None
        limite = "null" if not puncte else json.dumps([[min(q[0] for q in puncte), min(q[1] for q in puncte)],
                                                       [max(q[0] for q in puncte), max(q[1] for q in puncte)]])
        self._js(f"incadreaza({limite});")

    def mareste(self, factor: float, *_):
        nume = re.search(r"var (map_[0-9a-f]+) = L\.map", self._fisier.read_text(encoding="utf-8")) if self._gata else None
        if nume:
            self._js(f"{nume[1]}.{'zoomIn' if factor > 1 else 'zoomOut'}();")

    def _mesaj(self, titlu: str):
        parti = titlu.split("|")
        if parti[0] == "cadru":
            self._fotografie.start()
        elif parti[0] == "zona" and self.stare.plan:
            self.zona_apasata.emit(next((z.id for z in self.stare.plan.zone if _clasa(z.id) == parti[1]), None))
        elif parti[0] == "clic":
            if self.stare.mod_depozite:
                self.punct_ales.emit(float(parti[1]), float(parti[2]))
            else:
                self.zona_apasata.emit(None)

    def _fotografiaza(self):
        if not self.isVisible():
            return
        img = self.view.grab().toImage().convertToFormat(QtGui.QImage.Format.Format_RGB32)
        img.setDevicePixelRatio(1)
        self.scena.pune_cadru(img, self.devicePixelRatioF())
        for panou in self.scena.panouri:
            panou.update()
