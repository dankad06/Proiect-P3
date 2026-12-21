"""Sticla lichidă: fiecare panou arată ce e sub el, difuz în mijloc și refractat la margine.

Qt nu are „backdrop blur” pentru widget-uri. În schimb, tot ce e sub panouri e o singură imagine (cadrul
hărții, ținut de `Scena`), așa că fiecare panou își poate calcula singur sticla:

1. mijlocul e cadrul micșorat și mărit la loc (un blur ieftin);
2. pe o ramă de `RAMA` px, fiecare pixel se ia din alt loc al cadrului, împins spre interior după normala
   marginii. Exact așa deviază lumina marginea rotunjită a unei lentile: străzile se curbează și se oglindesc;
3. peste ele vine un voal alb, mai subțire la margine, și muchia luminoasă.

Forma (distanța până la margine, normala, voalul) depinde doar de colțuri, deci se calculează o dată, pe un
pătrat mic, și se întinde la mărimea panoului (`_intinde`), ca un 9-patch.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from ..qt import QtCore, QtGui, QtWidgets as W
from . import tema

Qt = QtCore.Qt
ARGB = QtGui.QImage.Format.Format_ARGB32_Premultiplied

RAMA = 15.0          # lățimea marginii care refractă, px (la capsule, cel mult o șesime din înălțime)
DEVIERE = 2.2        # cât de departe spre interior „se uită” marginea, în lățimi de ramă
UMBRA = 30           # cât iese umbra în afara panoului, px


def pixeli(img: QtGui.QImage) -> np.ndarray:
    """Pixelii unei imagini pe 32 de biți ca matrice uint32 (aceeași memorie, fără copiere)."""
    biti = img.bits()
    if hasattr(biti, "setsize"):      # PyQt6; PySide6 întoarce direct un memoryview
        biti.setsize(img.sizeInBytes())
    return np.frombuffer(biti, np.uint32).reshape(img.height(), img.bytesPerLine() // 4)[:, :img.width()]


def _distanta(latura: int, raza: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Distanța până la marginea unui pătrat rotunjit (pozitivă în interior) și normala spre exterior."""
    c = np.arange(latura) + 0.5 - latura / 2
    x, y = np.meshgrid(c, c)
    qx, qy = np.abs(x) - (latura / 2 - raza), np.abs(y) - (latura / 2 - raza)
    afara = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
    d = raza - (afara + np.minimum(np.maximum(qx, qy), 0))
    colt = (qx > 0) & (qy > 0)
    lung = np.maximum(afara, 1e-6)
    nx = np.where(colt, qx / lung, (qx >= qy).astype(float)) * np.sign(x)
    ny = np.where(colt, qy / lung, (qx < qy).astype(float)) * np.sign(y)
    return d, nx, ny


@lru_cache(maxsize=24)
def _forma(raza: float, dpr: float, alb: float, rama: float):
    """(voal ARGB, mască ARGB, deplasare x, deplasare y, amestec) pentru un pătrat mic cu colțurile date."""
    r, rama = raza * dpr, rama * dpr
    latura = 2 * int(np.ceil(max(r, rama) + 2)) + 1
    d, nx, ny = _distanta(latura, r)
    t = np.clip(d / rama, 0, 1)

    impins = DEVIERE * rama * (1 - t) ** 2.2
    dx, dy = np.rint(-nx * impins).astype(np.int32), np.rint(-ny * impins).astype(np.int32)
    amestec = np.where(d < rama, (1 - t) ** 0.7, 0.0)          # 1 = refractat, 0 = difuz

    voal = alb * (0.30 + 0.70 * t ** 1.4)
    # Muchia: lumina cade din stânga sus și iese prin dreapta jos, deci strălucesc două colțuri opuse.
    lumina = np.abs(nx * -0.55 + ny * -0.83) ** 1.6
    muchie = np.exp(-((d - 1.0 * dpr) / (0.9 * dpr)) ** 2) * (0.30 + 0.70 * lumina)
    ecou = np.exp(-((d - 5.0 * dpr) / (3.2 * dpr)) ** 2) * 0.22 * lumina
    alfa = np.clip(1 - (1 - voal) * (1 - muchie) * (1 - ecou), 0, 1)
    a = np.rint(alfa * 255).astype(np.uint32)
    voal_px = (a << 24) | (a << 16) | (a << 8) | a             # alb premultiplicat

    m = np.rint(np.clip(d + 0.5, 0, 1) * 255).astype(np.uint32)
    return voal_px, (m << 24) | (m << 16) | (m << 8) | m, dx, dy, amestec


def _indici(lungime: int, latura: int) -> np.ndarray:
    """Pentru fiecare pixel al panoului, coloana (sau rândul) din pătratul mic: colțurile exact, mijlocul repetat."""
    colt = latura // 2
    i = np.arange(lungime)
    return np.where(i < colt, i, np.where(i >= lungime - colt, i - lungime + latura, colt))


class _Placa:
    """Tot ce se poate pregăti pentru o anumită mărime de panou."""

    def __init__(self, latime: int, inaltime: int, raza: float, dpr: float, alb: float):
        voal, masca, dx, dy, amestec = _forma(raza, dpr, alb, min(RAMA, min(latime, inaltime) / dpr / 6))
        xs, ys = _indici(latime, voal.shape[1]), _indici(inaltime, voal.shape[0])
        grila = np.ix_(ys, xs)
        self.voal, self.masca = self._imagine(voal[grila]), self._imagine(masca[grila])
        y, x = np.nonzero(amestec[grila])
        rand, coloana = ys[y], xs[x]
        self.tinta = y * latime + x                                          # pixelii ramei …
        self.sy, self.sx = y + dy[rand, coloana], x + dx[rand, coloana]      # … și de unde își iau culoarea
        self.k = np.rint(amestec[rand, coloana] * 256).astype(np.uint32)
        self._sursa: tuple[tuple, np.ndarray] | None = None

    @staticmethod
    def _imagine(px: np.ndarray) -> QtGui.QImage:
        h, w = px.shape
        return QtGui.QImage(px.astype(np.uint32).tobytes(), w, h, w * 4, ARGB).copy()

    def _indici_sursa(self, cadru: QtGui.QImage, ox: int, oy: int) -> np.ndarray:
        cheie = (cadru.width(), cadru.height(), ox, oy)
        if self._sursa is None or self._sursa[0] != cheie:
            sy = np.clip(self.sy + oy, 0, cadru.height() - 1)
            sx = np.clip(self.sx + ox, 0, cadru.width() - 1)
            self._sursa = cheie, sy * cadru.width() + sx
        return self._sursa[1]

    def compune(self, cadru: QtGui.QImage, ceata: QtGui.QImage, ox: int, oy: int) -> QtGui.QImage:
        """Sticla panoului aflat la (ox, oy) în cadru, toate în pixeli reali."""
        w, h = self.voal.width(), self.voal.height()
        img = QtGui.QImage(w, h, ARGB)
        p = QtGui.QPainter(img)
        p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
        p.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_Source)
        kx, ky = ceata.width() / cadru.width(), ceata.height() / cadru.height()
        p.drawImage(QtCore.QRectF(0, 0, w, h), ceata, QtCore.QRectF(ox * kx, oy * ky, w * kx, h * ky))
        p.end()

        tinta = pixeli(img).reshape(-1)
        a = pixeli(cadru).reshape(-1).take(self._indici_sursa(cadru, ox, oy))
        b = tinta.take(self.tinta)
        # amestec pe perechi de canale (R+B, apoi G), fără să despachetăm pixelii
        rb = ((a & 0xFF00FF) * self.k + (b & 0xFF00FF) * (256 - self.k)) >> 8 & 0xFF00FF
        g = ((a & 0x00FF00) >> 8) * self.k + ((b & 0x00FF00) >> 8) * (256 - self.k) & 0x00FF00
        tinta[self.tinta] = 0xFF000000 | rb | g

        p = QtGui.QPainter(img)
        p.drawImage(0, 0, self.voal)
        p.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_DestinationIn)
        p.drawImage(0, 0, self.masca)
        p.end()
        return img


class Scena(W.QWidget):
    """Tot ce e sub sticlă. Straturile (harta desenată, harta web) îi dau cadrul; panourile stau deasupra."""

    def __init__(self, parinte: W.QWidget | None = None):
        super().__init__(parinte)
        self.dpr = 1.0                # pixeli reali per pixel logic în cadrul curent (vezi Harta._dpr_cadru)
        self.versiune = 0             # crește la fiecare cadru nou; panourile își refac sticla după ea
        self._cadru: QtGui.QImage | None = None
        self._ceata: QtGui.QImage | None = None
        self.panouri: list[Sticla] = []
        self.umbre = _Umbre(self)

    def pune_cadru(self, img: QtGui.QImage, dpr: float):
        self._cadru, self.dpr = img, dpr
        self._ceata = None            # se calculează doar dacă o cere un panou
        self.versiune += 1

    def cadru(self) -> QtGui.QImage | None:
        return self._cadru

    def ceata(self) -> QtGui.QImage | None:
        if self._ceata is None and self._cadru is not None:
            w, h = self._cadru.width(), self._cadru.height()
            R, S = Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode
            mic = self._cadru.scaled(max(1, w // 4), max(1, h // 4), R, S.FastTransformation)
            for impartit in (10, 20, 40, 24, 14, 8):
                mic = mic.scaled(max(2, w // impartit), max(2, h // impartit), R, S.SmoothTransformation)
            self._ceata = mic
        return self._ceata

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.umbre.setGeometry(self.rect())


class _Umbre(W.QWidget):
    """Umbrele tuturor panourilor, într-un singur strat între hartă și sticlă."""

    def __init__(self, scena: Scena):
        super().__init__(scena)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._cache: dict[tuple, QtGui.QImage] = {}

    def _imagine(self, w: int, h: int, raza: float) -> QtGui.QImage:
        cheie = (w, h, raza)
        if cheie not in self._cache:
            if len(self._cache) > 40:
                self._cache.clear()
            latura = 2 * int(raza + UMBRA + 2) + 1
            d, _, _ = _distanta(latura, raza + UMBRA)
            afara = np.clip((UMBRA - d) / UMBRA, 0, 1)
            a = np.rint(255 * 0.24 * np.where(d > 0, (1 - afara) ** 2.4, 0)).astype(np.uint32)
            px = (a << 24) | ((a * 3 // 255) << 16) | ((a * 58 // 255) << 8) | (a * 40 // 255)
            px = px[np.ix_(_indici(h + 2 * UMBRA, latura), _indici(w + 2 * UMBRA, latura))]
            self._cache[cheie] = _Placa._imagine(px)
        return self._cache[cheie]

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        for panou in self.parentWidget().panouri:
            if panou.isVisible() and panou.umbra:
                g = panou.geometry()
                raza = min(panou.raza, g.height() / 2)
                miez = int(raza * 0.3) + 1        # mijlocul umbrei e oricum acoperit de panou
                p.setClipRegion(QtGui.QRegion(self.rect()) - QtGui.QRegion(g.adjusted(miez, miez, -miez, -miez)))
                p.drawImage(g.x() - UMBRA, g.y() - UMBRA + 9, self._imagine(g.width(), g.height(), raza))


class Sticla(W.QWidget):
    """Un panou de sticlă care plutește peste scenă. Conținutul se pune în el ca în orice widget."""

    def __init__(self, scena: Scena, raza: float = 28, alb: float = 0.66, umbra: bool = True):
        super().__init__(scena)
        self.scena, self.raza, self.alb, self.umbra = scena, raza, alb, umbra
        self._placi: dict[tuple, _Placa] = {}
        self._cheie_img = None
        self._img: QtGui.QImage | None = None
        scena.panouri.append(self)

    def _sticla(self) -> QtGui.QImage | None:
        cadru, ceata = self.scena.cadru(), self.scena.ceata()
        if cadru is None or self.width() < 8 or self.height() < 8:
            return None
        dpr = self.scena.dpr
        marime = (round(self.width() * dpr), round(self.height() * dpr), min(self.raza, self.height() / 2), dpr, self.alb)
        if marime not in self._placi:      # două: una fină, una pentru cât timp harta se mișcă
            if len(self._placi) > 1:
                self._placi.pop(next(iter(self._placi)))
            self._placi[marime] = _Placa(*marime)
        cheie = (marime, self.scena.versiune, self.x(), self.y())
        if cheie != self._cheie_img:
            self._cheie_img = cheie
            self._img = self._placi[marime].compune(cadru, ceata, round(self.x() * dpr), round(self.y() * dpr))
            self._img.setDevicePixelRatio(dpr)
        return self._img

    def paintEvent(self, event):
        img = self._sticla()
        if img is not None:
            QtGui.QPainter(self).drawImage(QtCore.QPointF(0, 0), img)

    # umbra stă în alt widget, deci trebuie redesenată când panoul se mișcă
    def moveEvent(self, event):
        super().moveEvent(event)
        self.scena.umbre.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.scena.umbre.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.scena.umbre.update()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.scena.umbre.update()

    # clicurile pe sticlă nu trec la harta de dedesubt
    def mousePressEvent(self, event):
        event.accept()

    def mouseDoubleClickEvent(self, event):
        event.accept()

    def wheelEvent(self, event):
        event.accept()


class Foaie(Sticla):
    """Panou mic deschis dintr-un buton (depozite, vreme, export). Se închide la clic în afară sau cu Esc."""

    def __init__(self, scena: Scena, latime: int = 300):
        super().__init__(scena, raza=24, alb=0.80)
        self.latime = latime
        self.continut = W.QVBoxLayout(self)
        self.continut.setContentsMargins(12, 12, 12, 12)
        self.continut.setSpacing(2)
        self._ancora: W.QWidget | None = None
        self._tinta = QtCore.QPoint()
        self._anim = tema.animatie(self, 220, self._aluneca)
        self.hide()

    def deschide(self, ancora: W.QWidget, la_dreapta: bool = False, in_sus: bool = False,
                 x: int | None = None):
        if self.isVisible():
            self.inchide()
            return
        self._ancora = ancora
        self.setFixedWidth(self.latime)
        self.layout().activate()
        inalt = self.continut.heightForWidth(self.latime) if self.continut.hasHeightForWidth() else self.sizeHint().height()
        self.resize(self.latime, inalt)
        colt = ancora.mapTo(self.scena, QtCore.QPoint(0, 0))
        if x is None:
            x = colt.x() + (ancora.width() - self.latime if la_dreapta else 0)
        y = colt.y() - inalt - 10 if in_sus else colt.y() + ancora.height() + 10
        x = max(12, min(x, self.scena.width() - self.latime - 12))
        y = max(12, min(y, self.scena.height() - inalt - 12))
        self._tinta = QtCore.QPoint(x, y)
        self._sens = 1 if in_sus else -1
        self.move(x, y + self._sens * 14)
        self.raise_()
        self.show()
        W.QApplication.instance().installEventFilter(self)
        tema.porneste(self._anim, 0, 1)
        for copil in self.findChildren(W.QAbstractButton):
            copil.setFocus(Qt.FocusReason.PopupFocusReason)
            break

    def _aluneca(self, v: float):
        self.move(self._tinta.x(), self._tinta.y() + round(self._sens * 14 * (1 - v)))

    def inchide(self):
        if not self.isVisible():
            return
        W.QApplication.instance().removeEventFilter(self)
        avea_focus = self.isAncestorOf(W.QApplication.focusWidget()) if W.QApplication.focusWidget() else False
        self.hide()
        if avea_focus and self._ancora is not None:
            self._ancora.setFocus()

    def eventFilter(self, obiect, event):
        tip = event.type()
        if tip == QtCore.QEvent.Type.MouseButtonPress and isinstance(obiect, W.QWidget):
            if obiect is not self and not self.isAncestorOf(obiect):
                self.inchide()
                # al doilea clic pe butonul care a deschis foaia doar o închide
                return obiect is self._ancora
        elif tip == QtCore.QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            self.inchide()
            return True
        elif tip == QtCore.QEvent.Type.WindowDeactivate and obiect is self.window():
            self.inchide()
        return False
