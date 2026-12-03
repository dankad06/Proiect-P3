# Distribuție · EcoRoute Dispatcher ca .exe

Aici stă tot ce trebuie ca aplicația să ajungă un program Windows obișnuit (`EcoRoute Dispatcher.exe`, cu iconiță și detalii de versiune) și să fie publicată ca release pe GitHub.

| Fișier | Rol |
| --- | --- |
| [`construieste.ps1`](construieste.ps1) | Construiește totul: dependențe, iconiță, PyInstaller, arhivă `.zip`. |
| [`ecoroute.spec`](ecoroute.spec) | Rețeta PyInstaller: ce fișiere intră în aplicație (stiluri, iconițe, străzile OSM, șabloanele folium). |
| [`genereaza_resurse.py`](genereaza_resurse.py) | Desenează iconița `.ico` din emblema aplicației și fișa de versiune Windows. |
| [`lansare.py`](lansare.py) | Punctul de intrare al `.exe`-ului. |
| [`note/`](note) | Textul fiecărui release (`v0.1.0.md`, …). |
| [`../.github/workflows/release.yml`](../.github/workflows/release.yml) | Release automat pe GitHub la push-ul unui tag. |

## Build local

Din rădăcina proiectului, după ce ai făcut o dată `interfata/.venv` (vezi [`interfata/README.md`](../interfata/README.md)):

```powershell
.\distributie\construieste.ps1
```

Durează câteva minute. Rezultatul:

- `distributie\dist\EcoRoute Dispatcher\EcoRoute Dispatcher.exe` se poate porni direct;
- `distributie\dist\EcoRoute-Dispatcher-<versiune>-windows-x64.zip` e arhiva pentru release.

Aplicația e un folder, nu un singur `.exe`: QtWebEngine (harta interactivă) are ~300 MB, iar varianta „un singur fișier” ar trebui să-i despacheteze la fiecare pornire.

## Release nou pe GitHub

1. Crește versiunea în [`interfata/__init__.py`](../interfata/__init__.py) (`__version__ = "0.2.0"`).
2. Scrie notele în `distributie/note/v0.2.0.md`.
3. Fă commit, apoi tag și push:

```powershell
git tag v0.2.0
```

```powershell
git push origin main v0.2.0
```

GitHub Actions construiește `.exe`-ul pe Windows și publică release-ul cu arhiva atașată (tab-ul **Actions** arată progresul, iar **Releases** rezultatul). Dacă tag-ul nu corespunde cu `__version__`, build-ul se oprește înainte să publice ceva.
