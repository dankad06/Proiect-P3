# Construiește EcoRoute Dispatcher ca aplicație Windows (.exe) și o arhivează pentru release.
#
#   .\distributie\construieste.ps1                  # folosește interfata\.venv dacă există
#   .\distributie\construieste.ps1 -Python python   # alt interpretor (ex. în GitHub Actions)
#
# Rezultat: distributie\dist\EcoRoute Dispatcher\EcoRoute Dispatcher.exe
#           distributie\dist\EcoRoute-Dispatcher-<versiune>-windows-x64.zip

param([string]$Python = "", [switch]$CereInstaller)

$ErrorActionPreference = "Continue"   # pip și PyInstaller scriu pe stderr și când totul e în regulă
$radacina = Split-Path -Parent $PSScriptRoot

# PyInstaller caută fișierele Qt cu tipare glob, iar „[...]” dintr-o cale (ex. „[SCHOOL]”) e citit ca tipar:
# lipsesc atunci plugin-urile Qt și motorul web, iar .exe-ul nu pornește. Pe durata build-ului mapăm
# proiectul pe o literă de disc liberă (subst), cu o cale fără paranteze, și o ștergem la final.
if ($radacina -match '[\[\]]' -and -not $env:ECOROUTE_SUBST) {
    $litera = @('Z', 'Y', 'X', 'W', 'V', 'U', 'T', 'S') | Where-Object { -not (Test-Path "$($_):\") } | Select-Object -First 1
    if (-not $litera) { Write-Host "Nu găsesc o literă de disc liberă pentru subst." -ForegroundColor Red; exit 1 }
    Write-Host "Calea conține [ ]: construiesc din $($litera):\ (subst temporar)" -ForegroundColor Yellow
    subst "$($litera):" "$radacina"
    $cod = 1
    try {
        $env:ECOROUTE_SUBST = "1"
        $argumente = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "$($litera):\distributie\construieste.ps1")
        if ($Python) { $argumente += @("-Python", $Python) }
        if ($CereInstaller) { $argumente += "-CereInstaller" }
        & (Get-Process -Id $PID).Path @argumente
        $cod = $LASTEXITCODE
    } finally {
        subst "$($litera):" /d
        Remove-Item Env:ECOROUTE_SUBST -ErrorAction SilentlyContinue
    }
    exit $cod
}
Set-Location -LiteralPath $radacina

function Verifica($pas) {
    if ($LASTEXITCODE -ne 0) { Write-Host "EȘEC la: $pas" -ForegroundColor Red; exit 1 }
}

if (-not $Python) {
    $venv = Join-Path $radacina "interfata\.venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $venv) { $Python = $venv } else { $Python = "python" }
}
Write-Host "Python: $Python" -ForegroundColor Cyan

Write-Host "1/5 Dependențe" -ForegroundColor Cyan
& $Python -m pip install --disable-pip-version-check -q -r interfata/requirements.txt -r distributie/requirements-build.txt
Verifica "instalarea dependențelor"

Write-Host "2/5 Iconiță și fișa de versiune" -ForegroundColor Cyan
& $Python distributie/genereaza_resurse.py
Verifica "generarea resurselor"
$versiune = (& $Python -c "import interfata; print(interfata.__version__)").Trim()

Write-Host "3/5 PyInstaller (durează câteva minute)" -ForegroundColor Cyan
& $Python -m PyInstaller --noconfirm --clean --log-level WARN `
    --distpath distributie/dist --workpath distributie/build distributie/ecoroute.spec
Verifica "PyInstaller"

Write-Host "4/5 Arhivă .zip" -ForegroundColor Cyan
$arhiva = Join-Path $radacina "distributie\dist\EcoRoute-Dispatcher-$versiune-windows-x64.zip"
if (Test-Path -LiteralPath $arhiva) { Remove-Item -LiteralPath $arhiva }
# zipfile din Python, nu Compress-Archive: acela se încurcă în căile cu [ ] din Windows PowerShell 5.1
& $Python -c "import shutil, sys; shutil.make_archive(sys.argv[1][:-4], 'zip', 'distributie/dist', 'EcoRoute Dispatcher')" $arhiva
Verifica "arhivarea"

$mb = [math]::Round((Get-Item -LiteralPath $arhiva).Length / 1MB)
Write-Host "Arhivă portabilă: $arhiva ($mb MB)" -ForegroundColor Green

Write-Host "5/5 Installer (Inno Setup)" -ForegroundColor Cyan
$iscc = (Get-Command iscc -ErrorAction SilentlyContinue).Source
foreach ($loc in @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
                   "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe")) {
    if (-not $iscc -and (Test-Path -LiteralPath $loc)) { $iscc = $loc }
}
if (-not $iscc) {
    if ($CereInstaller) { Write-Host "EȘEC: Inno Setup (ISCC.exe) nu e instalat" -ForegroundColor Red; exit 1 }
    Write-Host "Inno Setup nu e instalat: sar peste installer (rămâne arhiva .zip)." -ForegroundColor Yellow
    exit 0
}
& $iscc /Q "/DAppVersion=$versiune" distributie/installer.iss
Verifica "Inno Setup"
$setup = Join-Path $radacina "distributie\dist\EcoRoute-Dispatcher-$versiune-Setup.exe"
$mb = [math]::Round((Get-Item -LiteralPath $setup).Length / 1MB)
Write-Host "Installer: $setup ($mb MB)" -ForegroundColor Green
