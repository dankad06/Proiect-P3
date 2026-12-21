"""Modulul 4 · exportul fișei de livrare în HTML sau PDF."""

from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path

from . import config
from .contracte import Planificare
from .qt import QtGui, QtPrintSupport

ETICHETE_STARE = {"neplanificata": "Neplanificată", "alocata": "Alocată", "in_traseu": "În traseu", "livrata": "Livrată"}


def format_durata(secunde: float) -> str:
    minute = round(secunde / 60)
    return f"{minute // 60} h {minute % 60:02d} min" if minute >= 60 else f"{minute} min"


def format_km(metri: float) -> str:
    return f"{metri / 1000:.1f} km".replace(".", ",")


def format_nr(valoare: float, zecimale: int = 1) -> str:
    """Număr cu virgulă zecimală, ca în română (0,4 · 1,25)."""
    return f"{valoare:.{zecimale}f}".replace(".", ",")


def cu_numar(n: int, singular: str, plural: str) -> str:
    """„1 comandă”, „8 comenzi”, „29 de comenzi”."""
    if n == 1:
        return f"1 {singular}"
    return f"{n} de {plural}" if n and (n % 100 == 0 or n % 100 >= 20) else f"{n} {plural}"


def adresa_scurta(adresa: str) -> str:
    """„Bulevardul Take Ionescu” → „Bd. Take Ionescu”, ca adresele să încapă în liste."""
    for lung, scurt in (("Bulevardul ", "Bd. "), ("Strada ", "Str. "), ("Splaiul ", "Spl. "), ("Aleea ", "Al. ")):
        adresa = adresa.replace(lung, scurt)
    return adresa


def format_distanta(metri: float) -> str:
    return f"{metri:.0f} m" if metri < 1000 else format_km(metri)


def fisa_html(plan: Planificare) -> str:
    d = plan.depozit
    culori = {z.id: config.CULORI_ZONE[i % len(config.CULORI_ZONE)] for i, z in enumerate(plan.zone)}
    comenzi = {c.id: c for c in plan.comenzi}
    meteo = (f"{plan.meteo.descriere}, {plan.meteo.temperatura_c:.0f} °C, vânt {plan.meteo.vant_kmh:.0f} km/h "
             f"· penalizare ×{plan.meteo.factor_penalizare:.2f}" if plan.meteo else "indisponibilă")

    sectiuni = []
    for zona in plan.zone:
        ruta = plan.rute.get(zona.id)
        ordine = ruta.ordine_comenzi if ruta else zona.id_comenzi
        randuri = "".join(
            f"<tr><td>{i}</td><td>#{escape(cid)}</td><td>{escape(comenzi[cid].destinatie)}</td>"
            f"<td>{ETICHETE_STARE.get(comenzi[cid].stare, comenzi[cid].stare)}</td><td>&#9744;</td></tr>"
            for i, cid in enumerate(ordine, 1) if cid in comenzi)
        rezumat = (f"{format_km(ruta.distanta_m)} · {format_durata(ruta.durata_s)} · urcare +{ruta.urcare_m:.0f} m"
                   if ruta else "rută negenerată")
        sectiuni.append(
            f'<h2><span style="color:{culori[zona.id]}">&#9679;</span> Zona {escape(zona.id)} '
            f'<small>· {len(ordine)} comenzi · {rezumat}</small></h2>'
            f'<table width="100%" cellspacing="0"><tr><th>#</th><th>Comandă</th><th>Destinație</th><th>Stare</th><th>Livrat</th></tr>{randuri}</table>')

    total_m = sum(r.distanta_m for r in plan.rute.values())
    total_s = max((r.durata_s for r in plan.rute.values()), default=0)
    return f"""<!doctype html>
<html lang="ro"><head><meta charset="utf-8"><title>Fișă de livrare · {escape(d.nume)}</title>
<style>
 body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1f3327; font-size: 10pt; }}
 h1 {{ color: #1f7a35; margin: 0 0 4px; }}
 h2 {{ font-size: 13pt; margin: 18pt 0 6pt; }}
 small {{ color: #5f7266; font-weight: normal; }}
 table {{ border-collapse: collapse; width: 100%; font-size: 10pt; }}
 th {{ background: #eaf5e4; text-align: left; }}
 th, td {{ border: 1px solid #d5e2d2; padding: 4pt 6pt; }}
 .meta td {{ border: 0; padding: 2px 14px 2px 0; }}
</style></head><body>
<h1>Fișă de livrare</h1>
<p><small>EcoSpeed Courier S.R.L. · EcoRoute Dispatcher · generată {datetime.now():%d.%m.%Y %H:%M}</small></p>
<table class="meta">
 <tr><td><b>Depozit</b></td><td>{escape(d.nume)} ({escape(d.id)}) {escape(d.adresa)}</td></tr>
 <tr><td><b>Comenzi</b></td><td>{len(plan.comenzi)} în {len(plan.zone)} zone</td></tr>
 <tr><td><b>Distanță totală</b></td><td>{format_km(total_m)}</td></tr>
 <tr><td><b>Durată (cel mai lung traseu)</b></td><td>{format_durata(total_s)}</td></tr>
 <tr><td><b>Vreme</b></td><td>{escape(meteo)}</td></tr>
</table>
{''.join(sectiuni)}
</body></html>"""


def salveaza(plan: Planificare, cale: str | Path) -> Path:
    """Salvează fișa. Formatul se alege după extensie: .pdf sau .html."""
    cale = Path(cale)
    html = fisa_html(plan)
    if cale.suffix.lower() == ".pdf":
        printer = QtPrintSupport.QPrinter(QtPrintSupport.QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QtPrintSupport.QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(cale))
        printer.setPageSize(QtGui.QPageSize(QtGui.QPageSize.PageSizeId.A4))
        document = QtGui.QTextDocument()
        document.setHtml(html)
        document.print(printer)
    else:
        cale.write_text(html, encoding="utf-8")
    return cale
