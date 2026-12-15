# Modul 1 — Baze de Date Spațiale (PostGIS)

Acest modul gestionează stocarea datelor vectoriale (rețeaua stradală din Timișoara extrasă din OpenStreetMap, depozitele și adresele de livrare), optimizarea interogărilor prin indecși spațiali **GIST** și funcțiile de proximitate și integrare pentru restul modulelor aplicației.

## Structura Fișierelor

* **`schema.sql`** — Definește extensia `postgis`, tabelele (`depozite`, `adrese_livrare`, `retea_stradala`), coloanele pentru integrarea cu Modulele 2 și 3 (`panta_procent`, `cluster_id`), coloanele de graf (`nod_start`, `nod_end`, `oneway`) și indecșii (`GIST` pe geometrii, B-tree pe noduri).
* **`conexiune.py`** — Gestionează conexiunea la baza de date PostgreSQL/PostGIS.
* **`initializare_db.py`** — Creează schema, încarcă rețeaua stradală a municipiului Timișoara (din cache-ul local `cache_osm.json`, iar dacă acesta lipsește o descarcă prin Overpass API), o taie în segmente și populează datele inițiale de test.
* **`segmentare.py`** — Logica de procesare a datelor OSM, fără bază de date: filtrarea drumurilor inexistente, tăierea străzilor la intersecții, interpretarea sensului unic și generarea adreselor de test.
* **`cache_osm.json`** — Cache local cu străzile din Timișoara (7.720 de străzi OSM), eliminând dependența de serverele Overpass la rulările ulterioare.
* **`functii_spatiale.py`** — Conține interogări spațiale optimizate cu operatorul KNN (`<->`) și distanțe geodezice (`::geography`):
  * `gaseste_cel_mai_apropiat_depozit(lat, lon)` → `(id, nume, distanta_metri, lat, lon)`
  * `aloca_depozite_pentru_toate_adresele()`
  * `gaseste_cel_mai_apropiat_segment_drum(lat, lon)`
* **`interogare.py`** — Interfața Python (CRUD) pentru citirea și actualizarea datelor din modulele 2, 3 și 4:
  * Citire: `obtine_toate_depozitele()`, `obtine_adrese_dupa_depozit(depozit_id)`, `obtine_retea_stradala()`
  * Actualizare (Modul 3): `actualizeaza_panta_segment(segment_id, panta_procent)`, `actualizeaza_cluster_adresa(adresa_id, cluster_id)`
* **`sursa_postgis.py`** — Clasa `SursaPostGIS`, legătura cu meniul/interfața. Întoarce obiecte `Depozit` și `Comanda` din `interfata/contracte.py`:
  * `depozite()`, `comenzi(id_depozit)`, `depozit_cel_mai_apropiat(lat, lon)`
* **`test_module1.py`** — Script de verificare cap-coadă a funcționalităților Modulului 1.

## Rețeaua stradală (pentru graf)

Tabelul `retea_stradala` conține **segmente**, nu străzi întregi. Fiecare stradă din OSM este tăiată la nodurile comune cu alte străzi (intersecții), așa că două segmente care se întâlnesc într-o intersecție au același ID de nod.

| Coloană | Semnificație |
|---|---|
| `nod_start`, `nod_end` | ID-urile nodurilor OSM de la capetele segmentului |
| `oneway` | `TRUE` dacă segmentul se parcurge doar de la `nod_start` la `nod_end` (include giratoriile și `oneway=-1`, deja inversat) |
| `osm_id` | ID-ul străzii OSM din care provine segmentul (mai multe segmente pot avea același `osm_id`) |
| `lungime_m` | Lungimea segmentului în metri |
| `panta_procent` | Completată de Modulul 3 |

Pentru `oneway = FALSE` segmentul se poate parcurge în ambele sensuri. Drumurile cu `highway = construction`, `proposed` sau `planned` sunt excluse.

`obtine_retea_stradala()` întoarce rândurile ca `(id, osm_id, nume_strada, tip_drum, lungime_m, panta_procent, geom_wkt, nod_start, nod_end, oneway)`.

## Instrucțiuni de Rulare

Toate comenzile se rulează din rădăcina proiectului (`Proiect-P3`):

1. **Instalarea dependențelor:**
   ```bash
   pip install -r baza_date/requirements.txt
   ```

2. **Pregătirea bazei de date:** instalează PostgreSQL cu extensia PostGIS, creează o bază de date goală (de exemplu `curierat_db`, din pgAdmin sau cu `CREATE DATABASE curierat_db;`) și pune numele bazei, utilizatorul și parola în `baza_date/conexiune.py`.

3. **Inițializarea datelor** (creează tabelele, încarcă rețeaua stradală tăiată în segmente, 3 depozite și 48 de adrese de test):
   ```bash
   python -m baza_date.initializare_db
   ```
   Scriptul poate fi rulat de mai multe ori: șterge și reîncarcă datele de test. Dacă tabelele existau deja dintr-o versiune mai veche, coloanele noi se adaugă automat.

4. **Verificarea modulului:**
   ```bash
   python -m baza_date.test_module1
   ```
   Scriptul afișează depozitele, alocarea comenzilor, rețeaua stradală (segmentele trebuie să aibă nod de start și de final) și rezultatele clasei `SursaPostGIS`.

## Folosirea din restul aplicației

```python
from baza_date.sursa_postgis import SursaPostGIS

sursa = SursaPostGIS()
for depozit in sursa.depozite():
    comenzi = sursa.comenzi(depozit.id)
```
