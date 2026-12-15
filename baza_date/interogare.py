from baza_date.conexiune import obtine_conexiune

def obtine_toate_depozitele():
    conn = obtine_conexiune()
    cur = conn.cursor()
    cur.execute("SELECT id, nume, ST_Y(geom) AS lat, ST_X(geom) AS lon FROM depozite;")
    rezultate = cur.fetchall()
    cur.close()
    conn.close()
    return rezultate

def obtine_adrese_dupa_depozit(depozit_id):
    conn = obtine_conexiune()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, adresa_text, ST_Y(geom) AS lat, ST_X(geom) AS lon, cluster_id FROM adrese_livrare WHERE depozit_alocat_id = %s;",
        (depozit_id,)
    )
    rezultate = cur.fetchall()
    cur.close()
    conn.close()
    return rezultate

def obtine_retea_stradala():
    """Un rând per segment: (id, osm_id, nume_strada, tip_drum, lungime_m, panta_procent,
    geom_wkt, nod_start, nod_end, oneway)."""
    conn = obtine_conexiune()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, osm_id, nume_strada, tip_drum, lungime_m, panta_procent, ST_AsText(geom), "
        "nod_start, nod_end, oneway FROM retea_stradala;"
    )
    rezultate = cur.fetchall()
    cur.close()
    conn.close()
    return rezultate

def actualizeaza_panta_segment(segment_id, panta_procent):
    conn = obtine_conexiune()
    cur = conn.cursor()
    cur.execute(
        "UPDATE retea_stradala SET panta_procent = %s WHERE id = %s;",
        (panta_procent, segment_id)
    )
    conn.commit()
    cur.close()
    conn.close()

def actualizeaza_cluster_adresa(adresa_id, cluster_id):
    conn = obtine_conexiune()
    cur = conn.cursor()
    cur.execute(
        "UPDATE adrese_livrare SET cluster_id = %s WHERE id = %s;",
        (cluster_id, adresa_id)
    )
    conn.commit()
    cur.close()
    conn.close()