MODULUL 3: SPATIAL DATA SCIENCE & RASTER
========================================

Acest modul face doua lucruri:

  1. Calculeaza panta fiecarui segment de strada dintr-un model de
     elevatie (DEM).
  2. Grupeaza comenzile pe zone, cate una pentru fiecare curier
     (algoritmul K-Means).


FISIERE
-------

analiza_spatiala/pregateste_dem.py
    Decupeaza zona Timisoara si netezeste DEM-ul.

analiza_spatiala/panta_strazi.py
    Calculeaza pantele si le salveaza in baza de date PostGIS.

clustering.py
    Clasa GrupareKMeans, folosita de interfata.

data/dem_timisoara.tif
    DEM-ul pregatit, folosit si de modulul 2.

Fisierele clip_dem.py, panta_drumuri.py si panta_drumuri_osm.py sunt
variante mai vechi. (au fost mutate in folderul "teste" intre timp)


CUM SE RULEAZA
--------------

Toate comenzile se ruleaza din folderul principal al proiectului.
Fiecare comanda se scrie pe un singur rand.

Instalare (o singura data):

py -m venv interfata/.venv

.\interfata\.venv\Scripts\python.exe -m pip install -r interfata/requirements.txt scikit-learn rasterio


PASUL 1: Pregatirea DEM-ului
(doar daca data/dem_timisoara.tif lipseste sau vrei sa il refaci)

  - Intra pe:
    https://portal.opentopography.org/raster?opentopoID=OTSDEM.032021.4326.3
  - Selecteaza dreptunghiul:
    Xmin 21.13, Ymin 45.69, Xmax 21.34, Ymax 45.81
  - Alege formatul GeoTiff.
  - Salveaza fisierul ca ml/data/dem_timisoara_clip.tif
  - Ruleaza:

.\interfata\.venv\Scripts\python.exe -m ml.analiza_spatiala.pregateste_dem


PASUL 2: Calculul pantelor
(necesita PostgreSQL cu PostGIS si baza de date curierat_db,
vezi baza_date/README.md)

.\interfata\.venv\Scripts\python.exe -m baza_date.initializare_db

.\interfata\.venv\Scripts\python.exe -m ml.analiza_spatiala.panta_strazi

Atentie: initializare_db reincarca strazile si sterge pantele, deci
dupa el trebuie rulat din nou panta_strazi.


PASUL 3: Clustering

In interfata/servicii.py, functia grupare() trebuie sa contina:

    from ml.clustering import GrupareKMeans
    return GrupareKMeans()

Metoda grupeaza(comenzi, nr_curieri) intoarce o lista de zone.
Fiecare comanda apare intr-o singura zona.


CUM FUNCTIONEAZA
----------------

Netezire:
    Filtru median 3 x 3. Fiecare pixel devine mediana vecinilor.

Panta (%):
    (altitudine_final - altitudine_start) / lungime x 100
    Valoare pozitiva = urcare de la nod_start spre nod_end.

Limite:
    Segmentele sub 30 m sunt calculate ca avand 30 m.
    Panta este limitata intre -10% si +10%.

Clustering:
    K-Means pe coordonate aproximate in metri. Numarul de zone este
    egal cu numarul de curieri (sau mai mic, daca sunt prea putine
    adrese diferite).


LIMITARI
--------

  - DEM-ul Copernicus include cladiri si vegetatie, deci unele pante
    pot fi false.
  - La rezolutia de 30 m, diferentele mici de relief nu se vad bine.
  - K-Means nu garanteaza un numar egal de comenzi pe curier.


SURSA DATELOR
-------------

Copernicus GLO-30 Digital Elevation Model (DLR, Airbus, prin programul
Copernicus al UE si ESA), descarcat de pe OpenTopography. Licenta cere
o mentiune de atribuire. Textul exact se copiaza din pagina setului
de date.