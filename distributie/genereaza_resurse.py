"""Generează resursele pentru .exe: iconița Windows (.ico) și fișa de versiune.

Rulat de `construieste.ps1`. Rezultatele ajung în `distributie/generat/` (ignorat de git).
"""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

RADACINA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADACINA))

from PyQt6 import QtCore, QtGui, QtSvg  # noqa: E402

import interfata  # noqa: E402

GENERAT = Path(__file__).resolve().parent / "generat"
EMBLEMA = RADACINA / "interfata" / "assets" / "emblema.svg"
MARIMI = (16, 24, 32, 48, 64, 128, 256)


def deseneaza_icoana(marime: int) -> QtGui.QImage:
    """Pătrat cu colțuri rotunjite, în stilul aplicației (sticlă deschisă), cu emblema în centru."""
    imagine = QtGui.QImage(marime, marime, QtGui.QImage.Format.Format_ARGB32_Premultiplied)
    imagine.fill(QtCore.Qt.GlobalColor.transparent)
    p = QtGui.QPainter(imagine)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
    margine = marime * 0.04
    r = QtCore.QRectF(margine, margine, marime - 2 * margine, marime - 2 * margine)
    raza = r.width() * 0.23
    fond = QtGui.QLinearGradient(r.topLeft(), r.bottomRight())
    fond.setColorAt(0, QtGui.QColor("#ffffff"))
    fond.setColorAt(0.55, QtGui.QColor("#e8f8ee"))
    fond.setColorAt(1, QtGui.QColor("#cfeedd"))
    p.setPen(QtGui.QPen(QtGui.QColor(31, 122, 54, 60), max(1.0, marime / 128)))
    p.setBrush(fond)
    p.drawRoundedRect(r, raza, raza)
    luciu = QtGui.QLinearGradient(0, r.top(), 0, r.center().y())
    luciu.setColorAt(0, QtGui.QColor(255, 255, 255, 170))
    luciu.setColorAt(1, QtGui.QColor(255, 255, 255, 0))
    p.setPen(QtCore.Qt.PenStyle.NoPen)
    p.setBrush(luciu)
    p.drawRoundedRect(r, raza, raza)

    svg = QtSvg.QSvgRenderer(str(EMBLEMA))
    cutie = svg.viewBoxF()
    latime = r.width() * (0.86 if marime <= 32 else 0.76)
    inaltime = latime * cutie.height() / cutie.width()
    tinta = QtCore.QRectF(0, 0, latime, inaltime)
    tinta.moveCenter(r.center())
    svg.render(p, tinta)
    p.end()
    return imagine


def scrie_ico(cale: Path):
    """Fișier .ico cu mai multe dimensiuni, fiecare stocată ca PNG (format acceptat de Windows Vista+)."""
    imagini = []
    for marime in MARIMI:
        tampon = QtCore.QBuffer()
        tampon.open(QtCore.QIODevice.OpenModeFlag.WriteOnly)
        deseneaza_icoana(marime).save(tampon, "PNG")
        imagini.append((marime, bytes(tampon.data())))
    antet = struct.pack("<HHH", 0, 1, len(imagini))
    pozitie = 6 + 16 * len(imagini)
    director, date = b"", b""
    for marime, png in imagini:
        latura = 0 if marime >= 256 else marime
        director += struct.pack("<BBBBHHII", latura, latura, 0, 0, 1, 32, len(png), pozitie)
        pozitie += len(png)
        date += png
    cale.write_bytes(antet + director + date)


def scrie_versiune(cale: Path, versiune: str):
    """Fișa de versiune pe care Windows o arată la Proprietăți → Detalii pentru .exe."""
    numere = (tuple(int(x) for x in versiune.split(".")) + (0, 0, 0, 0))[:4]
    cale.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numere}, prodvers={numere}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('041804b0', [
      StringStruct('CompanyName', 'EcoSpeed Courier'),
      StringStruct('FileDescription', 'EcoRoute Dispatcher'),
      StringStruct('FileVersion', '{versiune}'),
      StringStruct('InternalName', 'EcoRoute Dispatcher'),
      StringStruct('LegalCopyright', 'Proiect Programare III'),
      StringStruct('OriginalFilename', 'EcoRoute Dispatcher.exe'),
      StringStruct('ProductName', 'EcoRoute Dispatcher'),
      StringStruct('ProductVersion', '{versiune}')])]),
    VarFileInfo([VarStruct('Translation', [0x0418, 1200])])
  ]
)
""", encoding="utf-8")


def main():
    app = QtGui.QGuiApplication(sys.argv)  # noqa: F841 (randarea SVG are nevoie de o aplicație Qt)
    GENERAT.mkdir(exist_ok=True)
    scrie_ico(GENERAT / "ecoroute.ico")
    deseneaza_icoana(256).save(str(GENERAT / "ecoroute.png"))
    scrie_versiune(GENERAT / "versiune_windows.txt", interfata.__version__)
    print(f"Resurse generate în {GENERAT} (versiunea {interfata.__version__})")


if __name__ == "__main__":
    main()
