"""Demo Modulul 1 · Baze de date spațiale (PostGIS).

Arată: ce e în bază, indecșii GIST, interogările de proximitate (cel mai apropiat depozit și
cea mai apropiată stradă, cu operatorul KNN <->) și alocarea comenzilor pe depozite.

Rulare, din rădăcina proiectului (cu PostgreSQL pornit și baza inițializată):
    python -m demo.modul1_baza_date
"""
from demo.comun import titlu

from baza_date.conexiune import obtine_conexiune
from baza_date.functii_spatiale import gaseste_cel_mai_apropiat_depozit, gaseste_cel_mai_apropiat_segment_drum
from baza_date.interogare import obtine_adrese_dupa_depozit, obtine_toate_depozitele

PUNCT = ("Gara de Nord", 45.7506, 21.2086)    # punctul pentru interogările de proximitate


def interogare(sql, *parametri):
    conn = obtine_conexiune()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, parametri or None)   # fără parametri, `%` din LIKE rămâne literal
            return cur.fetchall()
    finally:
        conn.close()


def main():
    titlu("1. Ce conține baza de date")
    for tabel in ("depozite", "adrese_livrare", "retea_stradala"):
        print(f"  {tabel:16s} {interogare(f'SELECT count(*) FROM {tabel}')[0][0]:>6} rânduri")
    km = interogare("SELECT sum(lungime_m) / 1000 FROM retea_stradala")[0][0] or 0
    print(f"  rețea stradală   {km:>6.0f} km de străzi, tăiate la intersecții (noduri OSM)")

    titlu("2. Indecși spațiali GIST")
    for nume, definitie in interogare("SELECT indexname, indexdef FROM pg_indexes WHERE indexdef ILIKE '%gist%'"):
        print(f"  {nume:20s} {definitie.split(' USING ')[1]}")

    titlu(f"3. Proximitate: cel mai apropiat depozit de {PUNCT[0]} ({PUNCT[1]}, {PUNCT[2]})")
    id_, nume, distanta, lat, lon = gaseste_cel_mai_apropiat_depozit(PUNCT[1], PUNCT[2])
    print(f"  {nume} (id {id_}) la {distanta:.0f} m, în ({lat:.5f}, {lon:.5f})")
    segment = gaseste_cel_mai_apropiat_segment_drum(PUNCT[1], PUNCT[2])
    print(f"  Cea mai apropiată stradă: {segment[2]} (OSM {segment[1]}) la {segment[3]:.1f} m")

    titlu("4. Indexul e folosit? (EXPLAIN pe interogarea KNN)")
    plan = interogare(
        "EXPLAIN SELECT id FROM retea_stradala ORDER BY geom <-> ST_SetSRID(ST_MakePoint(%s, %s), 4326) LIMIT 1",
        PUNCT[2], PUNCT[1])
    for (rand,) in plan:
        print("  " + rand)

    titlu("5. Comenzile alocate pe depozite (cel mai apropiat depozit)")
    for id_d, nume, *_ in obtine_toate_depozitele():
        print(f"  {nume:26s} {len(obtine_adrese_dupa_depozit(id_d)):>3} comenzi")


if __name__ == "__main__":
    main()
