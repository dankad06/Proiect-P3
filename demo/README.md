# Demo · fiecare modul rulează separat

Pentru demonstrația de 5 minute de la laborator (săptămâna 12): baza de date e gata, iar algoritmii merg separat, ca scripturi. Fiecare script apelează doar codul modulului lui și scrie în consolă ce face. Modulele 2 și 3 deschid și câte o hartă.

Toate comenzile se rulează din rădăcina proiectului (`Proiect-P3`), cu mediul aplicației:

```powershell
.\interfata\.venv\Scripts\python.exe -m pip install -r interfata/requirements.txt
```

| Modul | Comandă | Ce arată |
| --- | --- | --- |
| 1 · Baze de date (PostGIS) | `.\interfata\.venv\Scripts\python.exe -m demo.modul1_baza_date` | Tabelele, indecșii GIST, cel mai apropiat depozit și cea mai apropiată stradă (KNN `<->`), planul `EXPLAIN`, comenzile pe depozite |
| 2 · Grafuri (NetworkX + A*) | `.\interfata\.venv\Scripts\python.exe -m demo.modul2_rutare` | Graful străzilor, tura unui curier cu A* (senin / ploaie / ninsoare), ordinea livrărilor, harta traseului |
| 3 · ML & Raster | `.\interfata\.venv\Scripts\python.exe -m demo.modul3_ml` | DEM-ul Timișoarei, pantele străzilor, gruparea comenzilor cu K-Means, harta zonelor |
| 4 · Interfața | `.\interfata\.venv\Scripts\python.exe -m interfata` | Aplicația completă, cu modulele legate |

Hărțile se salvează în `demo/rezultate/`. Cu `--fara-browser`, scripturile nu le mai deschid.

## Înainte de demo (o singură dată)

PostgreSQL cu PostGIS pornit, baza `curierat_db` creată (vezi [`baza_date/README.md`](../baza_date/README.md)), apoi:

```powershell
.\interfata\.venv\Scripts\python.exe -m baza_date.initializare_db
```

```powershell
.\interfata\.venv\Scripts\python.exe -m ml.analiza_spatiala.panta_strazi
```

Primul încarcă străzile, depozitele și adresele și alocă fiecare adresă celui mai apropiat depozit. Al doilea scrie panta fiecărei străzi din DEM. Fără PostgreSQL, modulele 2 și 3 merg pe datele demo, iar modulul 1 nu are ce arăta.
