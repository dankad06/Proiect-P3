"""Setările aplicației, într-un singur loc."""

# Centrul hărții și punctul pentru care cerem vremea când nu e ales niciun depozit.
CENTRU_HARTA = (45.7500, 21.2250)   # Timișoara, centrul zonei acoperite de rețeaua OSM din baza_date/
ZOOM_HARTA = 13

# Numărul implicit de curieri (zone) pentru gruparea comenzilor.
NR_CURIERI = 3

# Folosite doar de placeholder-ul de rutare; modulul 2 își are propriile valori.
VITEZA_CURIER_KMH = 15.0
TIMP_OPRIRE_S = 120

# Open-Meteo (gratuit, fără cheie API).
URL_OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_METEO_S = 6

# Culorile zonelor, în ordinea A, B, C, ... (paleta de sistem Apple: se deosebesc bine și pentru
# daltoniști; pentru text, interfața le închide automat până la contrastul cerut).
CULORI_ZONE = ["#34c759", "#af52de", "#ff9500", "#007aff", "#ff2d55", "#00c7be"]
