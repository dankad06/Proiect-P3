# -*- mode: python ; coding: utf-8 -*-
# Rețeta PyInstaller pentru EcoRoute Dispatcher. Se rulează prin construieste.ps1.
#
# Rezultatul e un folder (nu un singur .exe): cu QtWebEngine, varianta „un fișier” ar trebui să
# despacheteze ~300 MB la fiecare pornire. Folderul se arhivează apoi ca .zip pentru release.

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

AICI = Path(SPECPATH)
RADACINA = AICI.parent
GENERAT = AICI / "generat"
NUME = "EcoRoute Dispatcher"

date = [
    (str(RADACINA / "interfata" / "assets"), "interfata/assets"),
    # străzile OSM salvate de modulul 1: fundalul hărții offline și graful de rutare (modulul 2)
    (str(RADACINA / "baza_date" / "cache_osm.json"), "baza_date"),
    # DEM-ul Timișoarei (modulul 3): pantele străzilor și profilul de altitudine al rutelor
    (str(RADACINA / "ml" / "data" / "dem_timisoara.tif"), "ml/data"),
    # datele GDAL/PROJ de care are nevoie rasterio ca să citească DEM-ul
    *collect_data_files("rasterio"),
    # șabloanele HTML/JS folosite de folium la generarea hărții interactive
    *collect_data_files("folium"),
    *collect_data_files("branca"),
    *collect_data_files("xyzservices"),
]

a = Analysis(
    [str(AICI / "lansare.py")],
    pathex=[str(RADACINA)],
    datas=date,
    # importate în interiorul funcțiilor din servicii.py sau cu import_module, deci PyInstaller nu le vede singur
    hiddenimports=[
        # modulul 1 · PostGIS
        "baza_date", "baza_date.conexiune", "baza_date.interogare", "baza_date.functii_spatiale",
        "baza_date.sursa_postgis",
        # modulul 2 · graful străzilor și A*
        "grafuri.rutare", "grafuri.graf_nou.osm_loader", "grafuri.graf_nou.geo", "grafuri.graf_nou.elevation",
        "grafuri.DEMO_Programare_3.astar", "grafuri.DEMO_Programare_3.cost",
        "grafuri.DEMO_Programare_3.multistop", "grafuri.DEMO_Programare_3.graph_builder",
        "networkx", "shapely",
        # modulul 3 · K-Means și DEM
        "ml.clustering", "sklearn.cluster",
        # rasterio își încarcă singur submodulele (ex. rasterio.serde), deci le luăm pe toate
        *collect_submodules("rasterio"),
    ],
    excludes=["tkinter", "matplotlib", "IPython", "pytest"],
    noarchive=False,
)
# Motorul web vine cu resurse de depanare și ~50 de limbi: păstrăm doar ce folosește aplicația (~120 MB mai puțin).
LIMBI_PASTRATE = {"en-US.pak", "ro.pak"}


def necesar(intrare):
    destinatie = intrare[0].replace("\\", "/")
    nume = destinatie.rsplit("/", 1)[-1]
    if ".debug." in nume:
        return False
    if "/qtwebengine_locales/" in destinatie and nume not in LIMBI_PASTRATE:
        return False
    return True


a.datas = [d for d in a.datas if necesar(d)]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=NUME,
    icon=str(GENERAT / "ecoroute.ico"),
    version=str(GENERAT / "versiune_windows.txt"),
    console=False,          # aplicație de fereastră, fără consolă neagră în spate
    upx=False,
)

coll = COLLECT(exe, a.binaries, a.datas, name=NUME, upx=False)
