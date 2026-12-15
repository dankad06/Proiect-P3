from baza_date.functii_spatiale import gaseste_cel_mai_apropiat_depozit, aloca_depozite_pentru_toate_adresele
from baza_date.interogare import obtine_toate_depozitele, obtine_adrese_dupa_depozit, obtine_retea_stradala

if __name__ == "__main__":
    print("--- 1. Lista depozitelor din baza de date ---")
    depozite = obtine_toate_depozitele()
    for d in depozite:
        print(d)

    print("\n--- 2. Alocare automată comenzi către cel mai apropiat depozit ---")
    aloca_depozite_pentru_toate_adresele()

    print("\n--- 3. Test căutare cel mai apropiat depozit pentru Piața Unirii (45.7580, 21.2290) ---")
    cel_mai_apropiat = gaseste_cel_mai_apropiat_depozit(45.7580, 21.2290)
    print(f"Cel mai apropiat depozit: {cel_mai_apropiat[1]} (Distanță: {cel_mai_apropiat[2]:.2f} metri)")
    print(f"Coordonate: lat={cel_mai_apropiat[3]}, lon={cel_mai_apropiat[4]}")

    print("\n--- 4. Comenzi alocate pe depozite ---")
    total_alocate = 0
    for dep in depozite:
        comenzi = obtine_adrese_dupa_depozit(dep[0])
        total_alocate += len(comenzi)
        print(f"{dep[1]} (ID: {dep[0]}): {len(comenzi)} comenzi")
    primul_depozit = depozite[0]
    for cmd in obtine_adrese_dupa_depozit(primul_depozit[0])[:5]:
        print("  ", cmd)
    print(f"Total comenzi alocate: {total_alocate}")

    print("\n--- 5. Rețeaua stradală tăiată la intersecții ---")
    retea = obtine_retea_stradala()
    print(f"Segmente: {len(retea)}")
    fara_noduri = [r for r in retea if r[7] is None or r[8] is None]
    print(f"Segmente fără nod_start/nod_end: {len(fara_noduri)} (trebuie să fie 0)")
    print(f"Segmente cu sens unic: {sum(1 for r in retea if r[9])}")
    inexistente = [r for r in retea if r[3] in ("construction", "proposed", "planned")]
    print(f"Segmente de tip construction/proposed/planned: {len(inexistente)} (trebuie să fie 0)")
    for r in retea[:3]:
        print(f"  segment {r[0]}: {r[2]} | {r[3]} | {r[4]:.1f} m | nod {r[7]} -> {r[8]} | oneway={r[9]}")

    print("\n--- 6. SursaPostGIS (obiecte pentru interfață) ---")
    try:
        from baza_date.sursa_postgis import SursaPostGIS
    except ImportError as e:
        print(f"Pas sărit: {e}. Pasul 6 are nevoie de folderul interfata/ din proiectul complet.")
    else:
        sursa = SursaPostGIS()
        deps = sursa.depozite()
        print(deps)
        print(f"Comenzi pentru {deps[0].nume}: {len(sursa.comenzi(deps[0].id))}")
        print(sursa.depozit_cel_mai_apropiat(45.7580, 21.2290))
