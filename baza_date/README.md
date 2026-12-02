# Modul 1 — Baze de Date Spațiale (PostGIS)

Acest modul gestionează stocarea datelor vectoriale (rețeaua stradală din Timișoara extrasă din OpenStreetMap, depozitele și adresele de livrare), optimizarea interogărilor prin indecși spațiali **GIST** și funcțiile de proximitate și integrare pentru restul modulelor aplicației.

## Structura Fișierelor

* **`schema.sql`** — Definește extensia `postgis`, tabelele (`depozite`, `adrese_livrare`, `retea_stradala`), coloanele pentru integrarea cu Modulele 2 și 3 (`panta_procent`, `cluster_id`) și indecșii spațiali `GIST`.
* **`conexiune.py`** — Gestionează conexiunea la baza de date PostgreSQL/PostGIS.
* **`initializare_db.py`** — Creează schema, descarcă rețeaua stradală a municipiului Timișoara prin Overpass API (folosind cache-ul local `cache_osm.json` pentru rulare rapidă offline) și populează datele inițiale de test.
* **`cache_osm.json`** — Cache local cu cele 7.720 de segmente stradale din Timișoara, eliminând dependența de serverele Overpass la rulările ulterioare.
* **`functii_spatiale.py`** — Conține interogări spațiale optimizate cu operatorul KNN (`<->`) și distanțe geodezice (`::geography`):
  * `gaseste_cel_mai_apropiat_depozit(lat, lon)`
  * `aloca_depozite_pentru_toate_adresele()`
  * `gaseste_cel_mai_apropiat_segment_drum(lat, lon)`
* **`interogare.py`** — Interfața Python (CRUD) pentru citirea și actualizarea datelor din modulele 2, 3 și 4:
  * Citire: `obtine_toate_depozitele()`, `obtine_adrese_dupa_depozit(depozit_id)`, `obtine_retea_stradala()`
  * Actualizare (Modul 3): `actualizeaza_panta_segment(segment_id, panta_procent)`, `actualizeaza_cluster_adresa(adresa_id, cluster_id)`
* **`test_module1.py`** — Script de verificare cap-coadă a funcționalităților Modulului 1.

## Instrucțiuni de Rulare

Toate comenzile se rulează din rădăcina proiectului (`Proiect-P3`):

1. **Instalarea dependențelor:**
   ```bash
   pip install -r baza_date/requirements.txt
