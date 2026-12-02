import os
import ssl
import urllib.request
import urllib.parse
import json
import math
from baza_date.conexiune import obtine_conexiune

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

def calculeaza_lungime_m(coords):
    lungime = 0.0
    for i in range(len(coords) - 1):
        lon1, lat1 = math.radians(coords[i][0]), math.radians(coords[i][1])
        lon2, lat2 = math.radians(coords[i+1][0]), math.radians(coords[i+1][1])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
        lungime += 2 * 6371000 * math.asin(math.sqrt(a))
    return lungime

def insereaza_date_test():
    conn = obtine_conexiune()
    cur = conn.cursor()

    # 1. Inserăm 3 depozite de test în Timișoara (longitudine, latitudine)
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

    # 2. Inserăm câteva adrese de livrare de test
    adrese = [
        ("Piața Unirii nr. 1", 21.2290, 45.7580),
        ("Bulevardul Take Ionescu", 21.2380, 45.7565),
        ("Calea Șagului nr. 45", 21.2110, 45.7380)
    ]
    for text, lon, lat in adrese:
        cur.execute(
            "INSERT INTO adrese_livrare (adresa_text, geom) VALUES (%s, ST_SetSRID(ST_MakePoint(%s, %s), 4326));",
            (text, lon, lat)
        )

    # 3. Încărcăm rețeaua stradală din cache local sau din OpenStreetMap (Overpass API)
    cale_cache = os.path.join(os.path.dirname(__file__), "cache_osm.json")
    rezultat_osm = None

    if os.path.exists(cale_cache):
        print("Încarc rețeaua stradală din cache-ul local (cache_osm.json)...")
        with open(cale_cache, "r", encoding="utf-8") as f:
            rezultat_osm = json.load(f)
    else:
        # Excludem autostrăzile și scările, nepotrivite pentru biciclete
        overpass_query = """
        [out:json][timeout:60];
        way["highway"]["highway"!~"motorway|trunk|steps"](45.7300,21.2050,45.7700,21.2450);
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
                    break
            except Exception as e:
                print(f"Server ocupat ({e}), trec la următorul...")
                
        if rezultat_osm is None:
            raise RuntimeError("Toate serverele Overpass sunt ocupate momentan. Reîncearcă peste 1 minut.")

    cur.execute("DELETE FROM retea_stradala;")
    elemente = rezultat_osm.get("elements", [])
    segmente_salvate = 0
    
    for el in elemente:
        if el.get("type") == "way" and "geometry" in el and len(el["geometry"]) >= 2:
            osm_id = el["id"]
            tags = el.get("tags", {})
            nume = tags.get("name", "Fără nume")
            tip = tags.get("highway", "road")
            
            puncte = [(pt["lon"], pt["lat"]) for pt in el["geometry"]]
            lungime = calculeaza_lungime_m(puncte)
            wkt_coords = ", ".join([f"{lon} {lat}" for lon, lat in puncte])
            wkt_geom = f"LINESTRING({wkt_coords})"

            cur.execute(
                """
                INSERT INTO retea_stradala (osm_id, nume_strada, tip_drum, lungime_m, geom)
                VALUES (%s, %s, %s, %s, ST_GeomFromText(%s, 4326));
                """,
                (osm_id, nume[:250], tip[:50], lungime, wkt_geom)
            )
            segmente_salvate += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"Gata! Au fost salvate {segmente_salvate} segmente stradale și datele de test în PostGIS!")

if __name__ == "__main__":
    ruleaza_schema()
    insereaza_date_test()