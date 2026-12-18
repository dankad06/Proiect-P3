# Demo · fiecare modul rulează separat

Pentru demonstrația de 5 minute de la laborator (săptămâna 12): baza de date e gata, iar algoritmii merg separat, ca scripturi. Fiecare script apelează doar codul modulului lui și scrie în consolă, pas cu pas, ce face. Modulele 2 și 3 deschid și câte o hartă.

## Cum pornești un script

1. Deschide PowerShell în folderul `Proiect-P3` (în Explorer: clic dreapta în folder → „Deschide în Terminal”).
2. Verifică dacă PostgreSQL e pornit (vezi mai jos). Fără el, modulele 2 și 3 merg pe datele demo, iar modulul 1 nu are ce arăta.
3. Copiază comanda scriptului dorit și apasă Enter.

Instalarea bibliotecilor, o singură dată:

```powershell
.\interfata\.venv\Scripts\python.exe -m pip install -r interfata/requirements.txt
```

## Comenzile

### Modulul 1 · Baze de date (PostGIS)

```powershell
.\interfata\.venv\Scripts\python.exe -m demo.modul1_baza_date
```

Arată ce conține baza (depozite, adrese, segmente de stradă) și indecșii GIST. Caută cel mai apropiat depozit și cea mai apropiată stradă de Gara de Nord, cu operatorul KNN `<->`. Planul `EXPLAIN` arată că interogarea folosește indexul. La final apar comenzile alocate fiecărui depozit. Nu deschide nicio hartă.

### Modulul 2 · Grafuri (NetworkX + A*)

```powershell
.\interfata\.venv\Scripts\python.exe -m demo.modul2_rutare
```

Construiește graful străzilor pe care se merge cu bicicleta și calculează cu A* tura unui curier cu 8 adrese, pe vreme senină, ploaie și ninsoare. Afișează ordinea livrărilor și deschide harta traseului (`rezultate/modul2_traseu.html`).

### Modulul 3 · ML & Raster

```powershell
.\interfata\.venv\Scripts\python.exe -m demo.modul3_ml
```

Citește DEM-ul Timișoarei cu Rasterio și calculează panta fiecărei străzi. Grupează comenzile pe 3 curieri cu K-Means și deschide harta zonelor (`rezultate/modul3_zone.html`).

### Modulul 4 · Interfața

```powershell
.\interfata\.venv\Scripts\python.exe -m interfata
```

Pornește aplicația completă, cu toate modulele legate.

### Hărțile deja generate

```powershell
.\interfata\.venv\Scripts\python.exe -m demo.comun
```

Redeschide hărțile din `demo/rezultate/` fără să mai ruleze modulele.

Pentru ca scripturile să nu mai deschidă harta, adaugă `--fara-browser` la finalul comenzii.

**Nu deschide hărțile cu dublu-clic.** Ca fișier (`file:///…`), browserul nu trimite antetul Referer, iar OpenStreetMap blochează fundalul hărții („Access blocked”). Scripturile și `demo.comun` le deschid de pe `http://127.0.0.1`, unde fundalul apare.

## PostgreSQL e pornit?

```powershell
Get-Service postgresql*
```

`Running` înseamnă pornit. Dacă scrie `Stopped`, pornește-l din PowerShell deschis ca administrator:

```powershell
Start-Service postgresql-x64-17
```

Sau din `services.msc`: clic dreapta pe „postgresql-x64-17” → Start. În aplicație, pe pagina **Module**, Modulul 1 arată „Conectat” când baza răspunde.

## Înainte de demo (o singură dată)

PostgreSQL cu PostGIS pornit, baza `curierat_db` creată (vezi [`baza_date/README.md`](../baza_date/README.md)), apoi:

```powershell
.\interfata\.venv\Scripts\python.exe -m baza_date.initializare_db
```

```powershell
.\interfata\.venv\Scripts\python.exe -m ml.analiza_spatiala.panta_strazi
```

Primul încarcă străzile, depozitele și adresele și alocă fiecare adresă celui mai apropiat depozit. Al doilea scrie panta fiecărei străzi din DEM. Ordinea contează: `initializare_db` reîncarcă străzile și șterge pantele.
