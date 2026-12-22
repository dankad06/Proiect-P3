# Modulul 4 · EcoRoute Dispatcher (interfață grafică & API)

Aplicația desktop a dispecerului EcoSpeed Courier. Dispecerul alege un depozit, vede comenzile lui pe hartă, le grupează pe curieri (zone), generează câte o rută pentru fiecare zonă ținând cont de vreme și exportă fișa de livrare.

![Planul unui depozit: rutele pe harta Timișoarei și cronologia celor trei curieri](assets/previzualizare.png)

## Cum e gândită interfața

Harta ocupă toată fereastra: străzile reale ale Timișoarei, desenate cu alb peste un gradient verde, cu curbele de nivel din DEM în fundal. Restul plutește deasupra, pe panouri de sticlă.

- **Sticla e calculată din ce se află sub ea.** Fiecare panou ia bucata de hartă de dedesubt, o estompează și îi îndoaie marginea ca o lentilă ([`ui/sticla.py`](ui/sticla.py)). Când harta se mișcă, se mișcă și ce se vede prin panou.
- **Un singur buton principal**, care arată mereu pasul următor: „Fă planul” (grupare și rute), apoi „Confirmă planul”, apoi „Exportă fișa de livrare”. Numărul de curieri se poate schimba oricând, iar planul se reface singur.
- **Cronologia de jos** are un rând pentru fiecare curier: relieful traseului, opririle la ora estimată și ora întoarcerii. Dacă treci cu mouse-ul peste ea, vezi pe hartă unde e fiecare curier în acel moment.
- **Un clic pe o zonă** (în listă, pe hartă sau în cronologie) o evidențiază și arată opririle ei cu orele. Al doilea clic sau `Esc` revine la toate zonele.
- **Trei pagini:** Plan, Comenzi (tabel cu căutare și sortare) și Depozite (alegerea depozitului și cel mai apropiat depozit de un punct de pe hartă).
- **Trei exporturi:** fișa PDF (planul zilei și câte o pagină de semnat pentru fiecare curier), fișa HTML (pentru telefon, cu opriri de bifat și navigare la adresă) și harta interactivă Folium cu legendă.
- **Străzile în lucru apar întrerupte.** Rutarea le ocolește, fiindcă pe acolo nu se poate trece.
- **Un al doilea strat de hartă**, Folium cu OpenStreetMap, se pornește din butonul cu straturi sau cu `Ctrl+M`.

Orele opririlor sunt estimate în [`orar.py`](orar.py): durata rutei întoarsă de modulul 2 se împarte pe traseu, proporțional cu distanța, plus timpul de predare la fiecare adresă. După confirmare, poziția curierilor de pe hartă e tot estimată din orar, nu vine de la un GPS.

| Taste | Ce fac |
| --- | --- |
| `Ctrl+1`, `Ctrl+2`, `Ctrl+3` | Plan, Comenzi, Depozite |
| `Ctrl+F` | caută în comenzi |
| `Ctrl++`, `Ctrl+-`, `Ctrl+0` | mărește, micșorează, încadrează tot |
| `Ctrl+M` | schimbă stratul de hartă |
| `Esc` | înapoi la toate zonele |
| `F11`, `Ctrl+Q` | ecran complet, ieșire |

Fontul este Bahnschrift, inclus în Windows (literele indicatoarelor rutiere). Culorile zonelor sunt tonuri de cerneală, alese să stea lângă verde, și au fost verificate ca să se deosebească între ele și pentru persoanele care nu disting bine culorile, iar fiecare zonă are și o literă.

Fiecare modul al echipei se leagă printr-**o singură funcție** din [`servicii.py`](servicii.py). Dacă un modul nu poate porni (de exemplu baza de date e oprită), aplicația folosește în locul lui date demo din [`placeholder.py`](placeholder.py) și butonul „Module” din stânga sus arată asta.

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

Harta principală merge fără internet: străzile întregului oraș sunt în `assets/strazi_timisoara.json.gz` (date OpenStreetMap, reîmprospătate cu `python -m interfata.actualizeaza_strazi`), iar relieful din `ml/data/dem_timisoara.tif`. `PyQt6-WebEngine` și `folium` sunt pentru stratul OpenStreetMap; dacă lipsesc, butonul lui nu apare. Vremea vine de la [Open-Meteo](https://open-meteo.com) (fără cheie API). Fără internet, aplicația spune că vremea e indisponibilă, iar rutele se calculează fără penalizare.

## Ce face fiecare fișier

| Fișier | Rol |
| --- | --- |
| [`contracte.py`](contracte.py) | **Contractul cu echipa.** Clasele de date (`Depozit`, `Comanda`, `Zona`, `Ruta`, `Meteo`) și metodele pe care trebuie să le ofere fiecare modul. |
| [`servicii.py`](servicii.py) | **Panoul de conexiuni.** Aici alegi ce implementare folosește aplicația pentru modulele 1, 2, 3. |
| [`placeholder.py`](placeholder.py) | Implementările demo folosite până la integrare. Nu le modificați, doar le înlocuiți în `servicii.py`. |
| [`meteo.py`](meteo.py) | Clientul Open-Meteo și factorul de penalizare (ploaie ×1,2, ninsoare ×1,45, furtună ×1,6, vânt ≥ 25 km/h +0,1, sub 0 °C +0,1 pentru polei). |
| [`orar.py`](orar.py) | Din rută la ore: când ajunge curierul la fiecare oprire și unde se află la un moment dat. |
| [`export.py`](export.py) | Salvarea fișei de livrare și formatarea numerelor. |
| [`fisa.py`](fisa.py), [`fisa_harta.py`](fisa_harta.py) | Datele și harta fișei, comune pentru PDF și HTML. |
| [`fisa_pdf.py`](fisa_pdf.py), [`fisa_html.py`](fisa_html.py) | Cum arată fișa tipărită și cea pentru telefon. |
| [`fereastra.py`](fereastra.py) | Fereastra: ține starea aplicației, apelează modulele și așază panourile. |
| [`ui/panouri.py`](ui/panouri.py) | Panourile: plan, comenzi, depozite, navigare, vreme, mesaje. |
| [`ui/cronologie.py`](ui/cronologie.py) | Cronologia curierilor. |
| [`ui/harta.py`](ui/harta.py), [`ui/geodate.py`](ui/geodate.py) | Harta desenată cu `QPainter` și datele ei (străzi OSM, curbe de nivel). |
| [`actualizeaza_strazi.py`](actualizeaza_strazi.py) | Descarcă din nou străzile orașului de pe OpenStreetMap (se rulează rar, de mână). |
| [`ui/harta_web.py`](ui/harta_web.py) | Stratul Folium / OpenStreetMap și exportul hărții interactive. |
| [`ui/sticla.py`](ui/sticla.py) | Efectul de sticlă: estompare, refracție la margine, umbre. |
| [`ui/controale.py`](ui/controale.py), [`ui/tema.py`](ui/tema.py) | Butoane și câmpuri; culori, font, gradient, animații. |
| [`ui/lucru.py`](ui/lucru.py) | Rularea modulelor pe fire separate, ca fereastra să nu înghețe. |
| [`config.py`](config.py) | Centrul hărții (Timișoara), numărul implicit de curieri, culorile zonelor. |

## Cum îți legi modulul de meniu

Ai nevoie doar de [`contracte.py`](contracte.py) și [`servicii.py`](servicii.py). Interfața nu trebuie modificată.

1. **Scrie în folderul tău o clasă cu metodele cerute** (tabelul de mai jos). Nu e nevoie să moștenești nimic. Contează doar numele metodelor, parametrii și tipul rezultatului.
2. **Întoarce obiectele din `interfata.contracte`.** Coordonatele sunt `(lat, lon)` în WGS84 (EPSG:4326). Distanțele sunt în metri, duratele în secunde.
3. **În `servicii.py`, înlocuiește linia `return ...Demo()` cu clasa ta.** Liniile de import sunt deja scrise acolo, comentate.
4. **Pornește aplicația.** Apasă „Module”, în stânga sus: modulul tău apare „conectat” dacă totul e în regulă, „date demo” dacă s-a folosit placeholder-ul sau „nu respectă contractul” dacă lipsește o metodă.

Dacă modulul tău ridică o excepție, aplicația nu se închide: apare un mesaj cu eroarea, iar detaliile se scriu în consolă.

| Modul | Funcția din `servicii.py` | Metode cerute | Unde apar în interfață |
| --- | --- | --- | --- |
| **1 · `baza_date/`** | `sursa_date()` | `depozite() -> list[Depozit]`<br>`comenzi(id_depozit) -> list[Comanda]`<br>`depozit_cel_mai_apropiat(lat, lon) -> Depozit \| None` | Titlul panoului (alegerea depozitului), harta, paginile Comenzi și Depozite (inclusiv cel mai apropiat depozit) |
| **2 · `grafuri/`** | `rutare()` | `calculeaza_ruta(depozit, comenzi, id_zona, factor_meteo) -> Ruta` | Traseele de pe hartă, cronologia (relief și ore), detaliile zonei, fișa de livrare |
| **3 · `ml/`** | `grupare()` | `grupeaza(comenzi, nr_curieri) -> list[Zona]` | Lista de zone, culorile și contururile de pe hartă, coloana „Zonă” |

### Exemplu (modulul 1)

Modulul 1 e deja legat, prin clasa `SursaPostGIS` din `baza_date/sursa_postgis.py`. Dacă lipsește `psycopg2`, PostgreSQL nu răspunde sau tabelul `depozite` e gol, aplicația trece pe datele demo și scrie motivul în consolă. O clasă de acest fel arată, pe scurt, așa (pe tabelele din `baza_date/schema.sql`):

```python
# baza_date/sursa_postgis.py (simplificat)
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
