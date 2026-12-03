# Modulul 4 · EcoRoute Dispatcher (interfață grafică & API)

Aplicația desktop a dispecerului EcoSpeed Courier. Dispecerul alege un depozit, vede comenzile lui pe hartă, le grupează pe curieri (zone), generează câte o rută pentru fiecare zonă ținând cont de vreme și exportă fișa de livrare.

![Ecranul „Hartă & Rute” după apăsarea butonului Planifică (varianta cu harta offline, pe date demo)](assets/previzualizare.png)

**Până când modulele 1, 2 și 3 sunt gata, aplicația rulează cu placeholdere** (date demo, grupare și rute simplificate). Astfel interfața poate fi testată cap-coadă de acum, iar fiecare coleg își leagă modulul schimbând **o singură funcție** din [`servicii.py`](servicii.py).

## Pornire

Din rădăcina proiectului, cu Python 3.10 sau mai nou (o singură dată):

```powershell
python -m venv interfata/.venv
.\interfata\.venv\Scripts\python.exe -m pip install -r interfata/requirements.txt
```

Apoi, de fiecare dată:

```powershell
.\interfata\.venv\Scripts\python.exe -m interfata
```

`PyQt6-WebEngine` și `folium` sunt pentru harta interactivă (fundal OpenStreetMap). Dacă lipsesc, aplicația folosește automat o hartă desenată local, care merge și offline. Vremea vine de la [Open-Meteo](https://open-meteo.com) (fără cheie API). Fără internet, panoul arată „offline”, iar rutele se calculează fără penalizare.

## Ce face fiecare fișier

| Fișier | Rol |
| --- | --- |
| [`contracte.py`](contracte.py) | **Contractul cu echipa.** Clasele de date (`Depozit`, `Comanda`, `Zona`, `Ruta`, `Meteo`) și metodele pe care trebuie să le ofere fiecare modul. |
| [`servicii.py`](servicii.py) | **Panoul de conexiuni.** Aici alegi ce implementare folosește aplicația pentru modulele 1, 2, 3. |
| [`placeholder.py`](placeholder.py) | Implementările demo folosite până la integrare. Nu le modificați, doar le înlocuiți în `servicii.py`. |
| [`meteo.py`](meteo.py) | Clientul Open-Meteo și factorul de penalizare (ploaie ×1,2, ninsoare ×1,45, furtună ×1,6, vânt ≥ 25 km/h +0,1). |
| [`harta.py`](harta.py) | Harta: Folium în `QWebEngineView` sau varianta desenată cu `QPainter`. |
| [`export.py`](export.py) | Fișa de livrare în HTML sau PDF. |
| [`fereastra.py`](fereastra.py), [`componente.py`](componente.py), [`assets/stil.qss`](assets/stil.qss) | Interfața propriu-zisă. |
| [`config.py`](config.py) | Centrul hărții (Timișoara), numărul implicit de curieri, culorile zonelor. |

## Cum îți legi modulul de meniu

Ai nevoie doar de [`contracte.py`](contracte.py) și [`servicii.py`](servicii.py). Interfața nu trebuie modificată.

1. **Scrie în folderul tău o clasă cu metodele cerute** (tabelul de mai jos). Nu e nevoie să moștenești nimic. Contează doar numele metodelor, parametrii și tipul rezultatului.
2. **Întoarce obiectele din `interfata.contracte`.** Coordonatele sunt `(lat, lon)` în WGS84 (EPSG:4326). Distanțele sunt în metri, duratele în secunde.
3. **În `servicii.py`, înlocuiește linia `return ...Demo()` cu clasa ta.** Liniile de import sunt deja scrise acolo, comentate.
4. **Pornește aplicația.** În bara laterală, la „Stare module”, modulul tău trece din `demo` în `conectat`. Pagina **Module echipă** confirmă dacă clasa respectă contractul.

Dacă modulul tău ridică o excepție, aplicația nu se închide: apare un mesaj cu eroarea, iar bara de jos arată detaliile.

| Modul | Funcția din `servicii.py` | Metode cerute | Unde apar în interfață |
| --- | --- | --- | --- |
| **1 · `baza_date/`** | `sursa_date()` | `depozite() -> list[Depozit]`<br>`comenzi(id_depozit) -> list[Comanda]`<br>`depozit_cel_mai_apropiat(lat, lon) -> Depozit \| None` | Selectorul de depozit, harta, tabelele de comenzi, pagina „Depozite” (inclusiv căutarea de proximitate) |
| **2 · `grafuri/`** | `rutare()` | `calculeaza_ruta(depozit, comenzi, id_zona, factor_meteo) -> Ruta` | Traseele de pe hartă, cardul „Rută recomandată”, profilul de altitudine, ETA, fișa de livrare |
| **3 · `ml/`** | `grupare()` | `grupeaza(comenzi, nr_curieri) -> list[Zona]` | Culorile și contururile zonelor, coloana „Zonă”, „Comenzi grupate” |

### Exemplu (modulul 1)

Pentru modulul 1, `servicii.py` e deja pregătit: caută clasa `SursaPostGIS` în `baza_date/interogare.py`. Dacă clasa nu există încă, lipsește `psycopg2`, PostgreSQL nu răspunde sau tabelul `depozite` e gol, aplicația rămâne pe datele demo și scrie motivul în consolă. Nu trebuie modificat nimic în `interfata/`, doar adăugată clasa, de exemplu (pe tabelele din `baza_date/schema.sql`):

```python
# baza_date/interogare.py
from interfata.contracte import Comanda, Depozit
from baza_date.conexiune import obtine_conexiune


class SursaPostGIS:
    def depozite(self):
        con = obtine_conexiune()
        try:
            with con.cursor() as cur:
                cur.execute("SELECT id, nume, ST_Y(geom), ST_X(geom) FROM depozite ORDER BY id")
                return [Depozit(str(i), n, lat, lon) for i, n, lat, lon in cur.fetchall()]
        finally:
            con.close()

    def comenzi(self, id_depozit):
        ...  # SELECT id, adresa_text, ST_Y(geom), ST_X(geom) FROM adrese_livrare
             # WHERE depozit_alocat_id = %s  →  [Comanda(str(id), adresa_text, lat, lon, id_depozit, "alocata"), ...]

    def depozit_cel_mai_apropiat(self, lat, lon):
        ...  # SELECT id, nume, ST_Y(geom), ST_X(geom) FROM depozite
             # ORDER BY geom <-> ST_SetSRID(ST_MakePoint(%s, %s), 4326) LIMIT 1   (atenție: lon, lat)
```

`psycopg2` nu închide conexiunea la ieșirea din `with con:` (doar face commit), de aceea `close()` e în `finally`.

### Detalii pe module

- **Modulul 2.** Primește comenzile unei singure zone și `factor_meteo` (1,0 = vreme bună). Întoarce `Ruta` cu `puncte` (polilinia completă pe străzi, de la depozit înapoi la depozit), `ordine_comenzi`, `distanta_m` și `durata_s` (cu penalizarea meteo inclusă). Câmpurile `urcare_m`, `panta_medie_pct` și `profil_altitudine` vin din panta DEM (modulul 3) și sunt opționale.
- **Modulul 3.** Fiecare comandă trebuie să apară în exact o `Zona`. ID-urile zonelor sunt scurte (`"A"`, `"B"`, …), pentru că apar pe hartă și în tabele. Dacă folosiți DBSCAN și rămân puncte „zgomot”, puneți-le într-o zonă separată. Prelucrarea DEM cu Rasterio ajunge în interfață prin modulul 2 (`urcare_m`, `profil_altitudine`).
- **Testare fără a modifica `servicii.py`.** Fereastra acceptă implementările și direct: `FereastraDispecerat(sursa=..., rutare=..., grupare=...)`.

## Ce face aplicația acum

| Funcție | Stare |
| --- | --- |
| Navigare: Hartă & Rute, Comenzi, Depozite, Zone de livrare, Module echipă | gata |
| Selectare depozit → comenzi → **Planifică** (grupare + rute) / **Grupează zone** / **Optimizează traseu** | gata, pe placeholdere |
| Hartă interactivă cu depozite, comenzi colorate pe zone, contururi de zonă și rute | gata |
| Vreme în timp real (Open-Meteo, reîmprospătată la 10 min) și penalizare transmisă rutării | gata |
| Rută recomandată: durată, distanță, urcare, pantă medie, profil de altitudine; selectare pe zonă | gata |
| Căutare „cel mai apropiat depozit” după coordonate | gata, pe placeholder |
| Export fișă de livrare HTML / PDF | gata |
| Date reale din PostGIS | pregătit în `servicii.py`, așteaptă clasa `SursaPostGIS` din modulul 1 |
| A* pe graful stradal, K-Means/DBSCAN | așteaptă modulele 2–3 |

Operațiile modulelor (interogări, A*, clustering, API) rulează pe un fir separat, ca fereastra să nu înghețe.
