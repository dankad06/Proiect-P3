# -*- mode: python ; coding: utf-8 -*-
# Rețeta PyInstaller pentru EcoRoute Dispatcher. Se rulează prin construieste.ps1.
#
# Rezultatul e un folder (nu un singur .exe): cu QtWebEngine, varianta „un fișier” ar trebui să
# despacheteze ~300 MB la fiecare pornire. Folderul se arhivează apoi ca .zip pentru release.

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

AICI = Path(SPECPATH)
RADACINA = AICI.parent
GENERAT = AICI / "generat"
NUME = "EcoRoute Dispatcher"

date = [
    (str(RADACINA / "interfata" / "assets"), "interfata/assets"),
    # străzile OSM salvate de modulul 1: fundalul hărții offline
    (str(RADACINA / "baza_date" / "cache_osm.json"), "baza_date"),
    # șabloanele HTML/JS folosite de folium la generarea hărții interactive
    *collect_data_files("folium"),
    *collect_data_files("branca"),
    *collect_data_files("xyzservices"),
]

a = Analysis(
    [str(AICI / "lansare.py")],
    pathex=[str(RADACINA)],
    datas=date,
    # importate doar în interiorul funcțiilor din servicii.py, deci PyInstaller nu le vede singur
    hiddenimports=["baza_date", "baza_date.conexiune", "baza_date.interogare", "baza_date.functii_spatiale"],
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
