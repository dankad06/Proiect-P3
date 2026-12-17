import os
import ssl
import urllib.request
import urllib.parse
import json
from psycopg2.extras import execute_values
from baza_date.conexiune import obtine_conexiune
from baza_date.segmentare import (
    calculeaza_lungime_m,  # păstrat aici pentru compatibilitate cu importurile vechi
    filtreaza_ways,
    taie_in_segmente,
    genereaza_adrese_test,
    ZONA_OSM,
)

NUMAR_ADRESE_GENERATE = 45


def ruleaza_schema():
    conn = obtine_conexiune()
    cur = conn.cursor()

    cale_schema = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(cale_schema, "r", encoding="utf-8") as f:
        sql_script = f.read()

    cur.execute(sql_script)
    conn.commit()
    cur.close()
    conn.close()
    print("Schema și indecșii GIST au fost creați cu succes!")


def incarca_date_osm():
    """Citește rețeaua stradală din cache-ul local sau o descarcă de pe Overpass."""
    cale_cache = os.path.join(os.path.dirname(__file__), "cache_osm.json")

    if os.path.exists(cale_cache):
        print("Încarc rețeaua stradală din cache-ul local (cache_osm.json)...")
        with open(cale_cache, "r", encoding="utf-8") as f:
            return json.load(f)

    # Excludem autostrăzile și scările (nepotrivite pentru biciclete) și drumurile inexistente
    lat_min, lon_min, lat_max, lon_max = ZONA_OSM
    overpass_query = f"""
    [out:json][timeout:60];
    way["highway"]["highway"!~"motorway|trunk|steps|construction|proposed|planned"]({lat_min},{lon_min},{lat_max},{lon_max});
    out geom;
    """
    servere = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    ]
    data = urllib.parse.urlencode({"data": overpass_query}).encode("utf-8")

    for url in servere:
        try:
            print(f"Încerc descărcarea de pe {url}...")
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "ProiectCurierat/1.0"})
            with urllib.request.urlopen(req, timeout=90, context=ssl._create_unverified_context()) as response:
                rezultat_osm = json.loads(response.read().decode("utf-8"))
            # Salvăm local ca să nu mai depindem de servere pe viitor
            with open(cale_cache, "w", encoding="utf-8") as f:
                json.dump(rezultat_osm, f)
            return rezultat_osm
        except Exception as e:
            print(f"Server ocupat ({e}), trec la următorul...")

    raise RuntimeError("Toate serverele Overpass sunt ocupate momentan. Reîncearcă peste 1 minut.")


def insereaza_date_test():
    # 1. Rețeaua stradală (o citim prima, ca să putem alege adrese pe străzi reale)
    rezultat_osm = incarca_date_osm()
    ways = filtreaza_ways(rezultat_osm.get("elements", []))
    ignorate = len(rezultat_osm.get("elements", [])) - len(ways)
    segmente = taie_in_segmente(ways)

    conn = obtine_conexiune()
    cur = conn.cursor()

    # 2. Depozite de test în Timișoara (longitudine, latitudine)
    cur.execute("DELETE FROM adrese_livrare;")
    cur.execute("DELETE FROM depozite;")

    depozite = [
        ("Depozit Centru", 21.2257, 45.7537),
        ("Depozit Nord (Iulius)", 21.2289, 45.7663),
        ("Depozit Sud (Șagului)", 21.2095, 45.7350)
    ]
    for nume, lon, lat in depozite:
        cur.execute(
            "INSERT INTO depozite (nume, geom) VALUES (%s, ST_SetSRID(ST_MakePoint(%s, %s), 4326));",
            (nume, lon, lat)
        )

    # 3. Adrese de livrare de test: cele 3 fixe + ~45 generate pe străzi reale din cache
    adrese = [
        ("Piața Unirii nr. 1", 21.2290, 45.7580),
        ("Bulevardul Take Ionescu", 21.2380, 45.7565),
        ("Calea Șagului nr. 45", 21.2110, 45.7380)
    ]
    adrese += genereaza_adrese_test(ways, numar=NUMAR_ADRESE_GENERATE)
    for text, lon, lat in adrese:
        cur.execute(
            "INSERT INTO adrese_livrare (adresa_text, geom) VALUES (%s, ST_SetSRID(ST_MakePoint(%s, %s), 4326));",
            (text, lon, lat)
        )

    # 4. Segmentele de stradă (tăiate la intersecții)
    cur.execute("DELETE FROM retea_stradala;")
    randuri = []
    for s in segmente:
        wkt_coords = ", ".join(f"{lon} {lat}" for lon, lat in s["puncte"])
        randuri.append((
            s["osm_id"], s["nume"][:250], s["tip"][:50], s["lungime_m"],
            s["oneway"], s["nod_start"], s["nod_end"], f"LINESTRING({wkt_coords})",
        ))
    execute_values(
        cur,
        """
        INSERT INTO retea_stradala
            (osm_id, nume_strada, tip_drum, lungime_m, oneway, nod_start, nod_end, geom)
        VALUES %s
        """,
        randuri,
        template="(%s, %s, %s, %s, %s, %s, %s, ST_GeomFromText(%s, 4326))",
        page_size=1000,
    )

    conn.commit()
    cur.close()
    conn.close()
    print(
        f"Gata! {len(ways)} străzi (au fost ignorate {ignorate} drumuri inexistente) "
        f"au fost tăiate în {len(segmente)} segmente la intersecții, "
        f"plus {len(depozite)} depozite și {len(adrese)} adrese de test în PostGIS!"
    )


if __name__ == "__main__":
    from baza_date.functii_spatiale import aloca_depozite_pentru_toate_adresele

    ruleaza_schema()
    insereaza_date_test()
    # fără alocare, fiecare depozit ar avea 0 comenzi în aplicație
    aloca_depozite_pentru_toate_adresele()
