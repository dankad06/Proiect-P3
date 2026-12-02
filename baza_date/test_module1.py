from baza_date.functii_spatiale import gaseste_cel_mai_apropiat_depozit, aloca_depozite_pentru_toate_adresele
from baza_date.interogare import obtine_toate_depozitele, obtine_adrese_dupa_depozit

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

    primul_depozit = depozite[0]
    print(f"\n--- 4. Comenzi alocate pentru {primul_depozit[1]} (ID: {primul_depozit[0]}) ---")
    for cmd in obtine_adrese_dupa_depozit(primul_depozit[0]):
        print(cmd)