"""Demo Modulul 3 · Spatial Data Science & Raster.

Arată: DEM-ul Timișoarei (Rasterio), pantele străzilor calculate din el și gruparea comenzilor
pe zone cu K-Means (câte o zonă pentru fiecare curier). Salvează harta zonelor (HTML) și o deschide.

Rulare, din rădăcina proiectului:
    python -m demo.modul3_ml                   (adaugă --fara-browser ca să nu deschidă harta)
"""
import numpy as np
import rasterio

from demo.comun import IESIRE, date_livrare, deschide, titlu

from ml.analiza_spatiala.panta_strazi import CALE_DEM, calculeaza_pante
from ml.clustering import GrupareKMeans

NR_CURIERI = 3
CULORI = ["#34c759", "#af52de", "#ff9500", "#007aff", "#ff2d55", "#00c7be"]


def main():
    titlu("1. DEM-ul Timișoarei (Rasterio)")
    with rasterio.open(CALE_DEM) as src:
        alt = np.ma.masked_invalid(src.read(1, masked=True))
        print(f"  {CALE_DEM.name}: {src.width} x {src.height} pixeli, {src.crs}, pixel ≈ 30 m")
        print(f"  altitudini: {alt.min():.1f} – {alt.max():.1f} m (medie {alt.mean():.1f} m)")

    titlu("2. Panta fiecărei străzi (din altitudinile capetelor, limitată la ±10 %)")
    try:
        from baza_date.interogare import obtine_retea_stradala
        segmente = obtine_retea_stradala()
        pante, fara_date = calculeaza_pante(segmente)
        valori = np.abs([p for p, _ in pante])
        print(f"  {len(pante)} segmente din PostGIS · fără date în DEM: {fara_date}")
        print(f"  pantă medie {valori.mean():.2f} % · maximă {valori.max():.2f} % · peste 3 %: {(valori > 3).sum()} segmente")
        print("  (în bază le scrie: python -m ml.analiza_spatiala.panta_strazi)")
    except Exception as exc:
        print(f"  [!] Pantele se calculează pe segmentele din PostGIS, iar baza nu răspunde: {exc}")

    sursa, depozit, comenzi, eticheta = date_livrare()
    titlu(f"3. K-Means: {len(comenzi)} comenzi din {depozit.nume} → {NR_CURIERI} curieri ({eticheta})")
    zone = GrupareKMeans().grupeaza(comenzi, NR_CURIERI)
    dupa_id = {c.id: c for c in comenzi}
    for z in zone:
        print(f"  Zona {z.id}: {len(z.id_comenzi):>2} comenzi · " +
              ", ".join(dupa_id[c].destinatie for c in z.id_comenzi[:3]) + (" …" if len(z.id_comenzi) > 3 else ""))

    import folium
    harta = folium.Map(location=(depozit.lat, depozit.lon), zoom_start=14, tiles="OpenStreetMap")
    folium.Marker((depozit.lat, depozit.lon), tooltip=depozit.nume, icon=folium.Icon(color="green", icon="home")).add_to(harta)
    for i, z in enumerate(zone):
        for cid in z.id_comenzi:
            c = dupa_id[cid]
            folium.CircleMarker((c.lat, c.lon), radius=8, color="#ffffff", weight=2, fill=True, fill_opacity=0.95,
                                fill_color=CULORI[i % len(CULORI)], tooltip=f"Zona {z.id} · {c.destinatie}").add_to(harta)
    IESIRE.mkdir(exist_ok=True)
    cale = IESIRE / "modul3_zone.html"
    harta.save(str(cale))
    deschide(cale)


if __name__ == "__main__":
    main()
