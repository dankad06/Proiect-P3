"""Ce folosesc toate scripturile de demo: datele (din PostGIS sau demo) și deschiderea hărților."""
from __future__ import annotations

import sys
import webbrowser
from pathlib import Path

RADACINA = Path(__file__).resolve().parent.parent
IESIRE = Path(__file__).resolve().parent / "rezultate"     # hărțile HTML generate de demo

if str(RADACINA) not in sys.path:
    sys.path.insert(0, str(RADACINA))

if hasattr(sys.stdout, "reconfigure"):          # diacriticele în consola Windows
    sys.stdout.reconfigure(encoding="utf-8")


def titlu(text: str):
    print("\n" + "=" * 70 + f"\n  {text}\n" + "=" * 70)


def date_livrare():
    """(sursa, depozit, comenzi) din PostGIS dacă baza răspunde, altfel din datele demo."""
    try:
        from baza_date.sursa_postgis import SursaPostGIS
        sursa = SursaPostGIS()
        depozite = sursa.depozite()
        if not depozite:
            raise RuntimeError("baza nu are depozite (rulează: python -m baza_date.initializare_db)")
        eticheta = "PostGIS (date reale)"
    except Exception as exc:
        from interfata.placeholder import SursaDemo
        print(f"[!] PostGIS indisponibil, folosesc datele demo: {exc}")
        sursa, eticheta = SursaDemo(), "date demo"
        depozite = sursa.depozite()
    # depozitul cu cele mai multe comenzi
    depozit = max(depozite, key=lambda d: len(sursa.comenzi(d.id)))
    return sursa, depozit, sursa.comenzi(depozit.id), eticheta


def deschide(cale: Path, deschide_in_browser: bool = True):
    """Deschide harta în browser, de pe http://127.0.0.1, nu ca fișier.

    Serverul de tile-uri OpenStreetMap refuză cererile fără antetul Referer și desenează
    „Access blocked” peste hartă. O pagină deschisă ca file:///… nu trimite Referer, una servită
    de pe http://127.0.0.1 trimite. Serverul local trăiește doar până browserul a luat pagina:
    tile-urile vin apoi direct de la OpenStreetMap.
    """
    print(f"\nHarta: {cale}")
    if not deschide_in_browser or "--fara-browser" in sys.argv:
        return
    import functools
    import time
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    luata = []

    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            super().do_GET()
            if self.path.lstrip("/").split("?")[0] == cale.name:
                luata.append(True)

        def log_message(self, *args):   # fără o linie în consolă la fiecare cerere
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(cale.parent)))
    server.timeout = 0.5
    url = f"http://127.0.0.1:{server.server_address[1]}/{cale.name}"
    print(f"Se deschide în browser: {url}")
    webbrowser.open(url)
    limita = time.monotonic() + 60
    while not luata and time.monotonic() < limita:
        server.handle_request()
    server.server_close()
    if not luata:
        print("[!] Browserul nu a cerut harta în 60 s. Rulează din nou: python -m demo.comun")


if __name__ == "__main__":
    # Redeschide hărțile deja generate, fără să mai rulezi scripturile de demo.
    harti = sorted(IESIRE.glob("*.html"))
    if not harti:
        print(f"Nu există hărți în {IESIRE}. Rulează întâi: python -m demo.modul2_rutare / demo.modul3_ml")
    for h in harti:
        deschide(h)
