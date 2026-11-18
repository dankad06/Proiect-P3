# Modulul 4 · EcoRoute Dispatcher

Interfață desktop pentru dispecerul EcoSpeed Courier. Ecranul principal reunește depozitul de plecare, comenzile alocate, harta și vremea. Poți naviga și la listele de comenzi, depozite și zone de livrare.

![Ecranul de planificare cu harta schematică și panourile goale](assets/previzualizare.png)

### Pornire

Pe Windows, din rădăcina proiectului, creează mediul cu Python 3.10 sau mai nou și instalează dependențele o singură dată.

```powershell
python -m venv interfata/.venv
.\interfata\.venv\Scripts\python.exe -m pip install -r interfata/requirements.txt
```

Pornește apoi aplicația din rădăcina proiectului.

```powershell
.\interfata\.venv\Scripts\python.exe -m interfata
```

Dependența principală este PyQt6. Dintr-un mediu activ cu PyQt6 sau PySide6 instalat poți rula direct `python -m interfata`. Prototipul funcționează offline.

### Cum legăm modulele

Fiecare coleg lucrează în folderul propriu. Când o funcție este gata, trimite responsabilului de interfață calea de import, parametrii și un exemplu de rezultat.

| Modul | Ce așteaptă interfața | Unde apar datele |
| --- | --- | --- |
| 1 · `baza_date/` | Lista depozitelor și comenzile alocate unui depozit după ID | Selectorul de depozit și tabelele de comenzi |
| 2 · `grafuri/` | Punctele traseului în ordinea parcurgerii, distanța și durata estimată | Harta și indicatorii rutei |
| 3 · `ml/` | Asocierea dintre ID-ul comenzii și zonă. Datele de pantă pe segment merg la modulul de rutare | Coloana „Zonă” și pagina „Zone de livrare” |
| 4 · `interfata/` | Coordonatele depozitului pentru Open-Meteo și ruta finală pentru export | Panoul „Vreme” și fișa de livrare |

**Prima legătură este pregătită în [date.py](date.py).** Responsabilul de interfață adaptează rezultatele modulului 1 în cele două metode ale clasei `SursaDate`.

- `depozite()` întoarce obiecte `Depozit(id, nume)`. ID-ul este text și rămâne același chiar dacă se schimbă denumirea.
- `comenzi_pentru(id_depozit)` întoarce obiecte `Comanda(id, destinatie, zona=None)`. Zona poate lipsi până la integrarea modulului 3.
- O listă goală este un rezultat valid. Schimbarea depozitului actualizează ambele tabele de comenzi. Pentru probe, fereastra acceptă și `FereastraDispecerat(sursa=...)` cu un obiect care oferă aceleași metode.

### Roadmap

| Etapă | Când e gata |
| --- | --- |
| **1. Schelet desktop · realizat** | Aplicația pornește offline, cele patru pagini se deschid, iar harta schematică și câmpurile goale sunt vizibile. |
| **2. Depozite și comenzi** | Selecția unui depozit real afișează doar comenzile lui. Verificăm și un depozit fără comenzi. |
| **3. Zone și vreme** | Afișăm grupurile reale și vremea curentă din Open-Meteo. Stabilim cu modulul 2 penalizările de timp pentru ploaie și ninsoare și verificăm cazul în care API-ul este indisponibil. |
| **4. Rută pe hartă** | Stabilim cu modulul 2 ordinea coordonatelor și unitățile. Activăm „Generează ruta” când datele sunt disponibile și desenăm rezultatul A* pe o hartă interactivă. |
| **5. Fișă de livrare** | Exportăm în HTML/PDF depozitul, comenzile și rezumatul rutei. Verificăm fluxul complet cu datele echipei. |

În versiunea actuală, furnizorul întoarce liste goale. Harta este ilustrativă, vremea așteaptă conectarea la API, iar generarea rutei și exportul sunt dezactivate.
