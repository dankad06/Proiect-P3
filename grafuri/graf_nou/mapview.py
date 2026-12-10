"""Harta traseului: un fișier HTML (Leaflet + OpenStreetMap) care se deschide în browser."""
from __future__ import annotations

import json

_TEMPLATE = """<!DOCTYPE html>
<html lang="ro"><head><meta charset="utf-8">
<title>Traseu livrări</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
 html,body{height:100%;margin:0;font-family:system-ui,sans-serif}
 #map{height:100%}
 #info{position:absolute;z-index:1000;top:10px;right:10px;background:#fff;padding:10px 14px;
       border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.3);max-width:300px;font-size:14px}
 #info ol{padding-left:20px;margin:6px 0 0}
 .pin{background:#1f77b4;color:#fff;border-radius:50%;width:26px;height:26px;line-height:26px;
      text-align:center;font-weight:700;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.5)}
 .pin.depot{background:#2ca02c}
</style></head><body>
<div id="map"></div><div id="info"></div>
<script>
const D = __DATA__;
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const map = L.map('map');
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',
  {maxZoom: 19, attribution: '&copy; OpenStreetMap contributors'}).addTo(map);
const bounds = [];
if (D.coords.length > 1) {
  const line = L.polyline(D.coords, {color: '#d62728', weight: 5, opacity: .85}).addTo(map);
  bounds.push(...D.coords);
}
const pin = (lat, lon, label, cls, title) => {
  L.marker([lat, lon], {icon: L.divIcon({className: '', html: '<div class="pin ' + cls + '">' + label + '</div>',
    iconSize: [26, 26], iconAnchor: [13, 13]})}).addTo(map).bindPopup(esc(title));
  bounds.push([lat, lon]);
};
pin(D.depozit.lat, D.depozit.lon, 'D', 'depot', 'Depozit: ' + D.depozit.nume);
D.ordine.forEach(o => pin(o.lat, o.lon, o.pozitie, '', o.pozitie + '. ' + o.nume));
map.fitBounds(bounds, {padding: [40, 40]});
document.getElementById('info').innerHTML =
  '<b>Traseu livrări</b><br>Distanță: ' + D.distanta_km.toFixed(2) + ' km<br>' +
  'Urcare totală: ' + Math.round(D.urcare_m) + ' m<br>' +
  'Durată: ' + Math.round(D.durata_totala_min) + ' min (din care ' + Math.round(D.durata_deplasare_min) + ' pe drum)<br>' +
  'Vreme (factor): ' + D.weather_factor + '<ol>' +
  D.ordine.map(o => '<li>' + esc(o.nume) + '</li>').join('') + '</ol>';
</script></body></html>
"""


def save_map(result: dict, path: str = "traseu.html") -> str:
    """Scrie harta în `path` și întoarce calea."""
    payload = {
        "depozit": result["depozit"],
        "ordine": result["ordine"],
        "coords": [list(p) for p in (result["coords_latlon"] or [])],
        "distanta_km": result["distanta_km"],
        "urcare_m": result["urcare_m"],
        "durata_totala_min": result["durata_totala_min"],
        "durata_deplasare_min": result["durata_deplasare_min"],
        "weather_factor": result["weather_factor"],
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    with open(path, "w", encoding="utf-8") as f:
        f.write(_TEMPLATE.replace("__DATA__", data))
    return path
