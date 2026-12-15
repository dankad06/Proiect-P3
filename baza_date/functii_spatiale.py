from baza_date.conexiune import obtine_conexiune

def gaseste_cel_mai_apropiat_depozit(lat, lon):
    """Returnează (id, nume, distanta_metri, lat, lon) sau None dacă nu există depozite."""
    conn = obtine_conexiune()
    cur = conn.cursor()
    
    query = """
        SELECT 
            id, 
            nume, 
            ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distanta_metri,
            ST_Y(geom) AS lat,
            ST_X(geom) AS lon
        FROM depozite
        ORDER BY geom <-> ST_SetSRID(ST_MakePoint(%s, %s), 4326)
        LIMIT 1;
    """
    cur.execute(query, (lon, lat, lon, lat))
    rezultat = cur.fetchone()
    
    cur.close()
    conn.close()
    return rezultat

def aloca_depozite_pentru_toate_adresele():
    conn = obtine_conexiune()
    cur = conn.cursor()
    
    query = """
        UPDATE adrese_livrare a
        SET depozit_alocat_id = (
            SELECT d.id
            FROM depozite d
            ORDER BY d.geom <-> a.geom
            LIMIT 1
        );
    """
    cur.execute(query)
    conn.commit()
    cur.close()
    conn.close()
    print("Toate adresele au fost alocate către cel mai apropiat depozit!")

def gaseste_cel_mai_apropiat_segment_drum(lat, lon):
    conn = obtine_conexiune()
    cur = conn.cursor()
    
    query = """
        SELECT 
            id,
            osm_id,
            nume_strada,
            ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distanta_metri,
            ST_AsText(geom) AS geom_wkt
        FROM retea_stradala
        ORDER BY geom <-> ST_SetSRID(ST_MakePoint(%s, %s), 4326)
        LIMIT 1;
    """
    cur.execute(query, (lon, lat, lon, lat))
    rezultat = cur.fetchone()
    
    cur.close()
    conn.close()
    return rezultat