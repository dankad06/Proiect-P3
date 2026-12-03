# Proiect-P3 · EcoRoute Dispatcher

Proiect Programare III, geoinformatică. EcoSpeed Courier S.R.L. este o firmă de curierat urban pe bicicletă. Aplicația desktop optimizează rutele de livrare în funcție de panta terenului, de vreme și de gruparea comenzilor.

| Modul | Folder | Conținut |
| --- | --- | --- |
| 1 · Baze de date spațiale | [`baza_date/`](baza_date) | PostGIS: rețeaua stradală OSM, depozite, adrese, indecși GIST, interogări de proximitate |
| 2 · Analiză pe grafuri | [`grafuri/`](grafuri) | NetworkX: graful de transport, A* cu cost = distanță + pantă + factor meteo |
| 3 · Spatial Data Science & Raster | [`ml/`](ml) | Rasterio: panta din DEM. K-Means / DBSCAN: gruparea adreselor pe zone |
| 4 · Interfață grafică & API | [`interfata/`](interfata) | PyQt6, Open-Meteo, hartă Folium, export fișă HTML/PDF |

Pornire (din acest folder):

```powershell
python -m venv interfata/.venv
.\interfata\.venv\Scripts\python.exe -m pip install -r interfata/requirements.txt
.\interfata\.venv\Scripts\python.exe -m interfata
```

**Date reale (modulul 1):** aplicația citește depozitele și comenzile din PostGIS dacă PostgreSQL rulează și baza a fost inițializată (pașii sunt în [`baza_date/README.md`](baza_date/README.md); pe scurt: `python -m baza_date.initializare_db`). Altfel pornește pe date demo și scrie motivul în consolă.

**Pentru modulele 1–3:** interfața rulează deja cu date demo. Ca să vă legați modulul de meniu, citiți secțiunea [„Cum îți legi modulul de meniu”](interfata/README.md#cum-îți-legi-modulul-de-meniu). Pe scurt, scrieți o clasă cu metodele din [`interfata/contracte.py`](interfata/contracte.py) și schimbați o linie în [`interfata/servicii.py`](interfata/servicii.py).
