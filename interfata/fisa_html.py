"""Fișa de livrare ca pagină web: un singur fișier, fără internet, gândit pentru telefonul curierului.

Opririle se bifează pe măsură ce sunt predate (bifele rămân în browser), iar adresa deschide navigația.
Tipărită, pagina pune fiecare curier pe foaia lui.
"""

from __future__ import annotations

import json
from html import escape

from . import config
from .export import cu_numar
from .fisa import Fisa, FisaCurier
from .fisa_harta import HartaFisa
from .ui import geodate, tema

_CSS = """
:root { --cerneala: #07301F; --cerneala2: #2B5341; --verde: #0A5C3B; --linie: rgba(7, 48, 31, .13); }
* { box-sizing: border-box; }
body { margin: 0; color: var(--cerneala); font: 16px/1.45 Bahnschrift, "DIN Alternate", "Segoe UI", system-ui, sans-serif;
  background: #B4E3B4 linear-gradient(118deg, #EAF7D2, #B4E3B4 38%, #6CC79A 72%, #2E9C78) fixed; }
main { max-width: 1120px; margin: 0 auto; padding: 32px 20px 56px; }
h1, h2, p { margin: 0; text-wrap: pretty; }
h1 { font-size: clamp(30px, 5vw, 44px); font-weight: 600; line-height: 1.1; }
h2 { font-size: 26px; font-weight: 600; line-height: 1.15; }
.antet { display: flex; justify-content: space-between; gap: 24px; align-items: flex-start; }
.antet svg { width: 104px; flex: none; }
.unde { font-size: 19px; font-weight: 600; color: var(--verde); margin-top: 4px; }
.lead { font-size: 18px; margin-top: 18px; max-width: 62ch; }
.stins { color: var(--cerneala2); }
.sticla { background: rgba(250, 254, 247, .84); border: 1px solid rgba(255, 255, 255, .9); border-radius: 26px;
  box-shadow: 0 14px 34px rgba(7, 48, 31, .16); }
.harta { display: block; width: 100%; height: auto; border-radius: 20px; background: #CDE8CB; }
.plan { padding: 10px; margin-top: 26px; }
.curieri { display: flex; flex-wrap: wrap; gap: 6px 10px; padding: 14px 8px 6px; }
.curieri a { display: flex; align-items: center; gap: 10px; padding: 7px 16px 7px 7px; border-radius: 99px; color: inherit;
  text-decoration: none; min-height: 44px; }
.curieri a:hover { background: rgba(7, 48, 31, .07); }
.litera { flex: none; display: inline-grid; place-items: center; width: 32px; height: 32px; border-radius: 50%; color: #fff;
  font-weight: 600; background: var(--c); }
.curier { margin-top: 26px; padding: 22px; scroll-margin-top: 14px; display: grid; gap: 18px 26px;
  grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); align-items: start; }
.cap { grid-column: 1 / -1; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 16px; }
.cap .litera { width: 50px; height: 50px; font-size: 25px; }
.cap .ore { margin-left: auto; text-align: right; font-size: 22px; font-weight: 600; }
.cap .ore small { display: block; font-size: 15px; font-weight: 400; color: var(--cerneala2); }
.lipit { position: sticky; top: 16px; }
ol { list-style: none; margin: 0; padding: 0; }
li label { display: grid; grid-template-columns: 30px 52px minmax(0, 1fr) auto 28px; gap: 12px; align-items: center; min-height: 52px;
  padding: 5px 8px; border-bottom: 1px solid var(--linie); cursor: pointer; border-radius: 12px; }
li label:hover, li.aleasa label { background: rgba(7, 48, 31, .06); }
.nr { display: grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; background: var(--c); color: #fff;
  font-size: 14px; font-weight: 600; }
.ora { font-weight: 600; }
.adresa small { display: block; color: var(--cerneala2); }
.drum { color: var(--verde); font-weight: 600; font-size: 14px; padding: 12px 6px; text-underline-offset: 3px; }
input { appearance: none; width: 26px; height: 26px; margin: 0; border: 2px solid var(--cerneala2); border-radius: 8px;
  background: #fff; cursor: pointer; }
input:checked { border-color: var(--verde); background: var(--verde) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='3.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12.5l4.5 4.5L19 7.5'/%3E%3C/svg%3E") center / 20px no-repeat; }
:is(a, input):focus-visible { outline: 3px solid var(--cerneala); outline-offset: 2px; }
li.gata .adresa, li.gata .ora { opacity: .55; text-decoration: line-through; }
.inapoi { padding: 14px 8px 0 104px; color: var(--cerneala2); }
.oprire { cursor: pointer; }
.oprire.gata { opacity: .4; }
.oprire.aleasa circle { stroke-width: 4; r: 13px; }
footer { margin-top: 30px; font-size: 14px; }
@media screen and (max-width: 820px) {
  .curier { grid-template-columns: minmax(0, 1fr); padding: 16px 14px; }
  .lipit { position: static; }
  .cap .ore { margin-left: 0; text-align: left; width: 100%; }
  li label { gap: 0 9px; grid-template-columns: 30px 48px minmax(0, 1fr) 28px; }
  .drum { grid-column: 3; grid-row: 2; justify-self: start; padding: 4px 0 10px; }
  li input { grid-column: 4; grid-row: 1; }
}
@media print {
  @page { size: A4; margin: 14mm; }
  * { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  body { background: none; font-size: 11pt; }
  main { max-width: none; padding: 0; }
  .sticla { background: none; border: 0; box-shadow: none; padding: 0; }
  .curier { break-before: page; margin: 0; display: block; }
  .curier > * + * { margin-top: 5mm; }
  .lipit { position: static; }
  .drum, .ore small { display: none !important; }
  .curier .harta { width: auto; height: 92mm; margin: 0 auto; }
  .plan .harta { max-height: 170mm; }
  li { break-inside: avoid; }
  li label { min-height: 0; padding: 1.6mm 0; border-radius: 0; grid-template-columns: 30px 52px minmax(0, 1fr) 28px; }
  .adresa small { display: inline; margin-left: 3mm; }
  .inapoi { padding-top: 3mm; break-before: avoid; }
}
"""

_JS = """
const CHEIE = 'fisa:' + FISA;
const bife = new Set(JSON.parse(localStorage.getItem(CHEIE) || '[]'));
const toate = id => document.querySelectorAll(`[data-id="${CSS.escape(id)}"]`);
function arata() {
  document.querySelectorAll('li[data-id]').forEach(li => {
    const gata = bife.has(li.dataset.id);
    li.querySelector('input').checked = gata;
    toate(li.dataset.id).forEach(e => e.classList.toggle('gata', gata));
  });
  document.querySelectorAll('.curier').forEach(s => {
    const n = s.querySelectorAll('li[data-id]').length, k = s.querySelectorAll('li.gata').length;
    document.querySelectorAll(`[data-progres="${s.id}"]`).forEach(e => { e.textContent = `${k} din ${n} predate`; });
  });
}
document.addEventListener('change', e => {
  const id = e.target.closest('li')?.dataset.id;
  if (!id) return;
  e.target.checked ? bife.add(id) : bife.delete(id);
  localStorage.setItem(CHEIE, JSON.stringify([...bife]));
  arata();
});
function alege(id, da) { toate(id).forEach(e => e.classList.toggle('aleasa', da)); }
document.querySelectorAll('[data-id]').forEach(e => {
  e.addEventListener('mouseenter', () => alege(e.dataset.id, true));
  e.addEventListener('mouseleave', () => alege(e.dataset.id, false));
});
document.querySelectorAll('.oprire').forEach(o => o.addEventListener('click', () => {
  document.querySelector(`li[data-id="${CSS.escape(o.dataset.id)}"]`).scrollIntoView({behavior: 'smooth', block: 'center'});
}));
arata();
"""

_CASA = '<rect x="-14" y="-14" width="28" height="28" rx="9" fill="#07301F" stroke="#fff" stroke-width="2.5"/>' \
        '<path d="M-7-.5L0-7 7-.5H5V6H-5V-.5z" fill="#fff"/>'


def _strazi_svg(fisa: Fisa) -> str:
    """Străzile din jurul rutelor, o singură dată în pagină; fiecare hartă le refolosește cu <use>."""
    xy = [geodate.in_plan(fisa.plan.depozit.lat, fisa.plan.depozit.lon)]
    for c in fisa.curieri:
        xy += [geodate.in_plan(r.comanda.lat, r.comanda.lon) for r in c.randuri]
        xy += [geodate.in_plan(*q) for q in (c.ruta.puncte if c.ruta else ())]
    x0, x1 = min(q[0] for q in xy) - 1200, max(q[0] for q in xy) + 1200
    y0, y1 = min(q[1] for q in xy) - 1200, max(q[1] for q in xy) + 1200
    straturi = []
    for clasa, latime in (("santier", 1.6), ("mica", 1.7), ("medie", 2.9), ("mare", 4.2)):
        cai = []
        for poligon, d in geodate.fundal().strazi[clasa]:
            if d.right() < x0 or d.left() > x1 or d.bottom() < y0 or d.top() > y1:
                continue
            puncte = [(round(q.x()), round(q.y())) for q in poligon]
            cai.append(f"M{puncte[0][0]} {puncte[0][1]}l"
                       + " ".join(f"{b[0] - a[0]} {b[1] - a[1]}" for a, b in zip(puncte, puncte[1:])))
        intrerupt = ' stroke-dasharray="5 5" stroke-linecap="butt"' if clasa == "santier" else ""
        straturi.append(f'<path d="{"".join(cai)}" stroke-width="{latime}"{intrerupt}/>')
    return ('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><g id="strazi" fill="none" '
            'stroke="#fff" stroke-linecap="round" stroke-linejoin="round">'
            + "".join(s.replace("<path ", '<path vector-effect="non-scaling-stroke" ') for s in straturi) + "</g></defs></svg>")


def _harta(fisa: Fisa, curieri: list[FisaCurier], w: int, h: int, descriere: str) -> str:
    g = HartaFisa(fisa.plan, curieri, w, h)
    v = g.vedere
    parti = [f'<svg class="harta" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(descriere)}">'
             f'<use href="#strazi" transform="translate({w / 2 - v.x * v.scara:.2f} {h / 2 - v.y * v.scara:.2f}) scale({v.scara:.5f})"/>'
             f'<g font-size="11" text-anchor="middle" fill="{tema.CERNEALA_2}" stroke="#EEFAEC" stroke-width="3" '
             'stroke-linejoin="round" paint-order="stroke">']
    parti += [f'<text transform="translate({x:.1f} {y:.1f}) rotate({u:.1f})" dy=".35em">{escape(nume)}</text>'
              for nume, x, y, u in g.nume()]
    parti.append('</g><g fill="none" stroke-linecap="round" stroke-linejoin="round">')
    for alba in (True, False):
        for c, linie in g.rute:
            puncte = " ".join(f"{q.x():.1f},{q.y():.1f}" for q in linie)
            parti.append(f'<polyline points="{puncte}" stroke="{"#fff" if alba else c.culoare}" '
                         f'stroke-width="{7.5 if alba else 4.2}"/>')
    parti.append('</g><g font-size="12" font-weight="600" text-anchor="middle" stroke="#fff" stroke-width="2">')
    for c, r, q in g.opriri:
        parti.append(f'<g class="oprire" data-id="{escape(r.comanda.id)}" transform="translate({q.x():.1f} {q.y():.1f})">'
                     f'<title>{escape(r.comanda.destinatie)}{", " + r.ora if r.ora else ""}</title>'
                     f'<circle r="{g.RAZA}" fill="{c.culoare}"/><text dy=".36em" fill="#fff" stroke="none">{r.numar}</text></g>')
    parti.append(f'</g><g transform="translate({g.depozit.x():.1f} {g.depozit.y():.1f})">{_CASA}</g></svg>')
    return "".join(parti)


def _curier(fisa: Fisa, c: FisaCurier, i: int) -> str:
    randuri = []
    for r in c.randuri:
        k = r.comanda
        drum = f"https://www.google.com/maps/dir/?api=1&amp;destination={k.lat:.6f},{k.lon:.6f}&amp;travelmode=bicycling"
        randuri.append(
            f'<li data-id="{escape(k.id)}"><label><span class="nr">{r.numar}</span><span class="ora">{r.ora}</span>'
            f'<span class="adresa">{escape(k.destinatie)}<small>Comanda {escape(k.id)}</small></span>'
            f'<a class="drum" href="{drum}" target="_blank" rel="noopener">Navighează</a>'
            f'<input type="checkbox" aria-label="Predată: {escape(k.destinatie)}"></label></li>')
    ore = (f'<p class="ore">{c.pleaca} – {c.intoarce}<small data-progres="c{i}"></small></p>' if c.ruta
           else f'<p class="ore">Fără rută<small data-progres="c{i}"></small></p>')
    inapoi = f'<p class="inapoi">Înapoi la depozit la {c.intoarce}.</p>' if c.ruta else ""
    return (f'<section class="curier sticla" id="c{i}" style="--c:{c.culoare}"><div class="cap"><span class="litera">'
            f'{escape(c.zona)}</span><div><h2>Curier {escape(c.zona)}</h2><p class="stins">{c.rezumat}</p></div>{ore}</div>'
            f'<div class="lipit">{_harta(fisa, [c], 480, 420, f"Traseul curierului {c.zona}")}</div>'
            f'<div><ol>{"".join(randuri)}</ol>{inapoi}</div></section>')


def scrie(fisa: Fisa) -> str:
    emblema = (config.ASSETS / "emblema.svg").read_text(encoding="utf-8")
    legaturi = "".join(
        f'<a href="#c{i}" style="--c:{c.culoare}"><span class="litera">{escape(c.zona)}</span><span>'
        f'{cu_numar(len(c.randuri), "oprire", "opriri")}{", până la " + c.intoarce if c.ruta else ""}</span></a>'
        for i, c in enumerate(fisa.curieri))
    cheie = json.dumps(f"{fisa.plan.depozit.id}:{fisa.plecare:%Y-%m-%dT%H:%M}")
    return f"""<!doctype html>
<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(fisa.titlu)}</title><style>{_CSS}</style></head><body>
{_strazi_svg(fisa)}
<main>
<header class="antet"><div><h1>Fișa de livrare</h1>
<p class="unde">{escape(fisa.plan.depozit.nume)}, {fisa.plecare:%d.%m.%Y}</p></div>{emblema}</header>
<p class="lead">{escape(fisa.rezumat)}</p>
<p class="stins">{escape(fisa.vreme)}</p>
<div class="plan sticla">{_harta(fisa, fisa.curieri, 1060, 600, "Rutele tuturor curierilor")}
<nav class="curieri" aria-label="Curieri">{legaturi}</nav></div>
{"".join(_curier(fisa, c, i) for i, c in enumerate(fisa.curieri))}
<footer>EcoSpeed Courier, făcut cu EcoRoute Dispatcher. Străzi: © OpenStreetMap contributors.</footer>
</main><script>const FISA = {cheie};{_JS}</script></body></html>"""
