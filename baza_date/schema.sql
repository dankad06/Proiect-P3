CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. Tabelul pentru depozite
CREATE TABLE IF NOT EXISTS depozite (
    id SERIAL PRIMARY KEY,
    nume VARCHAR(100) NOT NULL,
    geom GEOMETRY(Point, 4326) NOT NULL
);

-- 2. Tabelul pentru adresele de livrare
CREATE TABLE IF NOT EXISTS adrese_livrare (
    id SERIAL PRIMARY KEY,
    adresa_text VARCHAR(255),
    depozit_alocat_id INT REFERENCES depozite(id),
    cluster_id INT DEFAULT NULL,
    geom GEOMETRY(Point, 4326) NOT NULL
);

-- 3. Tabelul pentru rețeaua stradală (extrasă din OpenStreetMap).
--    Fiecare rând este un SEGMENT de graf: o bucată de stradă între două intersecții.
--    nod_start / nod_end sunt ID-urile nodurilor OSM (două segmente care se întâlnesc
--    într-o intersecție au același ID de nod). Pentru oneway = TRUE segmentul se
--    parcurge doar de la nod_start la nod_end.
CREATE TABLE IF NOT EXISTS retea_stradala (
    id SERIAL PRIMARY KEY,
    osm_id BIGINT,
    nume_strada VARCHAR(255),
    tip_drum VARCHAR(50),
    lungime_m DOUBLE PRECISION,
    panta_procent DOUBLE PRECISION DEFAULT 0.0,
    nod_start BIGINT,
    nod_end BIGINT,
    oneway BOOLEAN DEFAULT FALSE,
    geom GEOMETRY(LineString, 4326) NOT NULL
);

-- Asigurăm existența coloanelor noi dacă tabelele erau deja create
ALTER TABLE adrese_livrare ADD COLUMN IF NOT EXISTS cluster_id INT DEFAULT NULL;
ALTER TABLE retea_stradala ADD COLUMN IF NOT EXISTS panta_procent DOUBLE PRECISION DEFAULT 0.0;
ALTER TABLE retea_stradala ADD COLUMN IF NOT EXISTS nod_start BIGINT;
ALTER TABLE retea_stradala ADD COLUMN IF NOT EXISTS nod_end BIGINT;
ALTER TABLE retea_stradala ADD COLUMN IF NOT EXISTS oneway BOOLEAN DEFAULT FALSE;

-- Crearea indecșilor spațiali (GIST)
CREATE INDEX IF NOT EXISTS idx_depozite_geom ON depozite USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_adrese_geom ON adrese_livrare USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_retea_geom ON retea_stradala USING GIST (geom);

-- Indecși pentru construirea grafului (căutare după nod)
CREATE INDEX IF NOT EXISTS idx_retea_nod_start ON retea_stradala (nod_start);
CREATE INDEX IF NOT EXISTS idx_retea_nod_end ON retea_stradala (nod_end);
