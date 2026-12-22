"""Setările aplicației, într-un singur loc."""

from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
STRAZI = ASSETS / "strazi_timisoara.json.gz"      # fundalul hărții, făcut de actualizeaza_strazi.py

# Centrul hărții și punctul pentru care cerem vremea când nu e ales niciun depozit.
CENTRU_HARTA = (45.7500, 21.2250)   # Timișoara, centrul zonei acoperite de rețeaua OSM din baza_date/
ZOOM_HARTA = 13

# Numărul implicit de curieri (zone) pentru gruparea comenzilor.
NR_CURIERI = 3

# Viteza medie și cât stă curierul la o adresă. Le folosesc rutarea (modulul 2) și orarul din interfață.
VITEZA_CURIER_KMH = 15.0
TIMP_OPRIRE_S = 120

# Open-Meteo (gratuit, fără cheie API).
URL_OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_METEO_S = 6

# Culorile zonelor, în ordinea A, B, C, ...: ocru, albastru, prună, petrol, cărămiziu, trandafiriu. Tonuri
# stinse, ca de cerneală, care stau lângă verdele hărții fără să strige. Se deosebesc între ele și pentru
# daltoniști (verificate pe #CDEBCF: contrast minim 3:1, diferență OKLab minimă 8 simulat, 15 normal).
CULORI_ZONE = ["#bf6e06", "#174f9e", "#77307c", "#1c88b2", "#923924", "#bb5581"]
