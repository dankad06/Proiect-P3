"""Panourile de sticlă: planul, depozitele, comenzile și cele câteva capsule din jurul hărții.

Panourile nu iau decizii. Primesc datele prin metoda `arata(...)` și anunță prin semnale ce a apăsat
dispecerul; restul se întâmplă în `interfata/fereastra.py`.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from .. import config
from ..contracte import Comanda, Depozit, Planificare
from ..export import adresa_scurta, cu_numar, format_durata, format_km, format_nr
from ..orar import Orar
from ..qt import QtCore, QtGui, QtWidgets as W, Signal
from . import tema
from .controale import Buton, Camp, Comutator, NumarCurieri, RandMeniu, _are_focus_vizibil, _CuFocus, _inel_focus
from .sticla import Scena, Sticla
from .tema import Greutate, culoare_zona, cu_alfa

Qt = QtCore.Qt
LATIME = 344             # panoul din stânga
STARI = {"neplanificata": "Neplanificată", "alocata": "Alocată", "in_traseu": "În traseu", "livrata": "Livrată"}


def goleste(layout: W.QLayout):
    while layout.count():
        w = layout.takeAt(0).widget()
        if w:
            w.hide()           # deleteLater șterge abia la următorul ciclu; până atunci s-ar vedea peste cele noi
            w.deleteLater()


def adauga(layout: W.QLayout, w: W.QWidget):
    """Un widget nou e „ascuns” până la următorul ciclu Qt și n-ar conta la înălțimea panoului; îl arătăm acum."""
    layout.addWidget(w)
    w.show()


class Derulare(W.QScrollArea):
    """Zonă derulabilă care cere exact înălțimea conținutului, ca panoul să fie atât de înalt cât are de spus."""

    def __init__(self, continut: W.QWidget):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(W.QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Maximum)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setWidget(continut)

    def sizeHint(self):
        return QtCore.QSize(200, self.widget().sizeHint().height())

    def minimumSizeHint(self):
        return QtCore.QSize(100, min(120, self.widget().sizeHint().height()))


class PanouStanga(Sticla):
    def __init__(self, scena: Scena):
        super().__init__(scena)
        self.coloana = W.QVBoxLayout(self)
        self.coloana.setContentsMargins(22, 18, 22, 20)
        self.coloana.setSpacing(0)

    def inaltime_dorita(self) -> int:
        self.coloana.invalidate()
        self.coloana.activate()
        return (self.coloana.totalHeightForWidth(LATIME) if self.coloana.hasHeightForWidth()
                else self.coloana.totalSizeHint().height())


# ==================================================================== planul


class TitluDepozit(_CuFocus, W.QAbstractButton):
    """Numele depozitului e titlul panoului și, în același timp, butonul cu care îl schimbi."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(40)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Schimbă depozitul")

    def sizeHint(self):
        return QtCore.QSize(200, 40)

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect())
        lat = tema.scrie(p, r.adjusted(0, 0, -34, 0), self.text(), 25, Greutate.DemiBold)
        cerc = QtCore.QRectF(min(lat + 8, r.width() - 28), r.center().y() - 12, 26, 26)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(cu_alfa(tema.CERNEALA, 0.16 if self.underMouse() else 0.08))
        p.drawEllipse(cerc)
        tema.deseneaza_icoana(p, "jos", cerc.adjusted(5, 5.5, -5, -4.5), grosime=2.6)
        if _are_focus_vizibil(self):
            _inel_focus(p, r, 10)


class RandZona(_CuFocus, W.QAbstractButton):
    def __init__(self, id_zona: str, culoare: str, detaliu: str, durata: str):
        super().__init__()
        self.setText(f"Zona {id_zona}")
        self.culoare, self.detaliu, self.durata = culoare, detaliu, durata
        self.setFixedHeight(60)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleDescription(f"{detaliu}, {durata}")
        self._hover = 0.0
        self._anim = tema.animatie(self, 200, self._la_hover)

    def _la_hover(self, v):
        self._hover = v
        self.update()

    def sizeHint(self):
        return QtCore.QSize(200, 60)

    def enterEvent(self, event):
        tema.porneste(self._anim, self._hover, 1)

    def leaveEvent(self, event):
        tema.porneste(self._anim, self._hover, 0)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(self.rect())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QtGui.QColor(self.culoare))      # bara se umflă spre text când mouse-ul e pe rând
        p.drawRoundedRect(QtCore.QRectF(0, 11, 5 + 7 * self._hover, r.height() - 22), 2.5 + self._hover, 2.5 + self._hover)
        zona = r.adjusted(18 + 6 * self._hover, 0, -1, 0)
        lat = tema.scrie(p, zona.adjusted(0, 9, 0, -29), self.durata, 17, Greutate.DemiBold, dreapta=True)
        tema.scrie(p, zona.adjusted(0, 9, -lat - 8, -29), self.text(), 17, Greutate.DemiBold)
        tema.scrie(p, zona.adjusted(0, 31, 0, -8), self.detaliu, 14, culoare=tema.CERNEALA_2)
        if _are_focus_vizibil(self):
            _inel_focus(p, r, 14)


class ListaOpriri(W.QWidget):
    """Traseul unui curier ca o linie de tramvai: depozit, opriri numerotate cu ora, înapoi la depozit."""

    oprire_sub_mouse = Signal(object)
    RAND = 40

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.randuri: list[tuple[str, str, str | None]] = []      # (text, ora, id comandă sau None)
        self.culoare = tema.VERDE
        self.oprire: str | None = None

    def arata(self, orar: Orar | None, comenzi: list[Comanda], culoare: str, plecare: datetime):
        self.culoare = culoare
        if orar:
            def ora(s):
                return f"{plecare + timedelta(seconds=s):%H:%M}"
            self.randuri = ([("Pleacă din depozit", ora(0), None)]
                            + [(adresa_scurta(o.comanda.destinatie), ora(o.ajunge_s), o.comanda.id) for o in orar.opriri]
                            + [("Înapoi la depozit", ora(orar.durata_s), None)])
        else:
            self.randuri = [(adresa_scurta(c.destinatie), "", c.id) for c in comenzi]
        self.setFixedHeight(self.RAND * len(self.randuri))
        self.updateGeometry()
        self.update()

    def sizeHint(self):
        return QtCore.QSize(200, self.RAND * len(self.randuri))

    def evidentiaza(self, id_comanda: str | None):
        if id_comanda != self.oprire:
            self.oprire = id_comanda
            self.update()

    def mouseMoveEvent(self, event):
        i = int(event.position().y() // self.RAND)
        self.oprire_sub_mouse.emit(self.randuri[i][2] if 0 <= i < len(self.randuri) else None)

    def leaveEvent(self, event):
        self.oprire_sub_mouse.emit(None)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        H, x = self.RAND, 13.0
        if len(self.randuri) > 1:
            p.setPen(QtGui.QPen(QtGui.QColor(self.culoare), 4))
            p.drawLine(QtCore.QPointF(x, H / 2), QtCore.QPointF(x, H * (len(self.randuri) - 0.5)))
        numar = 0
        for i, (text, ora, cid) in enumerate(self.randuri):
            r = QtCore.QRectF(0, i * H, self.width(), H)
            numar += cid is not None
            if not r.intersects(QtCore.QRectF(event.rect())):
                continue
            c = QtCore.QPointF(x, r.center().y())
            if cid is not None and cid == self.oprire:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(cu_alfa(tema.CERNEALA, 0.09))
                p.drawRoundedRect(r.adjusted(0, 2, 0, -2), 13, 13)
                p.setPen(QtGui.QPen(QtGui.QColor(self.culoare), 4))
                p.drawLine(QtCore.QPointF(x, r.top() + 2), QtCore.QPointF(x, r.bottom() - 2))
            if cid is None:
                p.setPen(QtGui.QPen(QtGui.QColor(self.culoare), 3))
                p.setBrush(QtGui.QColor("#FFFFFF"))
                p.drawRoundedRect(QtCore.QRectF(c.x() - 7, c.y() - 7, 14, 14), 4.5, 4.5)
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QtGui.QColor(self.culoare))
                p.drawEllipse(c, 11, 11)
                tema.scrie(p, QtCore.QRectF(c.x() - 14, c.y() - 10, 28, 21), str(numar), 12, Greutate.DemiBold,
                           "#FFFFFF", centrat=True)
            zona = r.adjusted(36, 0, -10, 0)
            lat = tema.scrie(p, zona, ora, 14, Greutate.DemiBold, dreapta=True) if ora else 0
            tema.scrie(p, zona.adjusted(0, 0, -lat - 10, 0), text, 14,
                       culoare=tema.CERNEALA if cid is not None else tema.CERNEALA_2)


class PanouPlan(PanouStanga):
    cere_depozite = Signal()
    curieri_schimbati = Signal(int)
    actiune = Signal(str)                # planifica | confirma | exporta
    zona_aleasa = Signal(object)
    oprire_sub_mouse = Signal(object)

    def __init__(self, scena: Scena):
        super().__init__(scena)
        c = self.coloana
        self.titlu = TitluDepozit()
        self.titlu.clicked.connect(self.cere_depozite)
        c.addWidget(self.titlu)
        self.rezumat = tema.eticheta(px=15, culoare=tema.CERNEALA_2, pe_randuri=True)
        c.addWidget(self.rezumat)
        c.addSpacing(16)

        # vederea de ansamblu: numărul de curieri și zonele
        self.ansamblu = W.QWidget()
        a = W.QVBoxLayout(self.ansamblu)
        a.setContentsMargins(0, 0, 0, 0)
        a.setSpacing(0)
        self.curieri = NumarCurieri(config.NR_CURIERI, len(config.CULORI_ZONE))
        self.curieri.schimbat.connect(self.curieri_schimbati)
        a.addWidget(self.curieri)
        self.zone = W.QWidget()
        self.lista_zone = W.QVBoxLayout(self.zone)
        self.lista_zone.setContentsMargins(0, 0, 0, 0)
        self.lista_zone.setSpacing(2)
        self.derulare_zone = Derulare(self.zone)
        a.addSpacing(12)
        a.addWidget(self.derulare_zone)
        c.addWidget(self.ansamblu)

        # vederea unei singure zone
        self.detaliu = W.QWidget()
        d = W.QVBoxLayout(self.detaliu)
        d.setContentsMargins(0, 0, 0, 0)
        d.setSpacing(0)
        rand = W.QHBoxLayout()
        rand.setSpacing(8)
        self.inapoi = Buton(icoana="inapoi", inalt=34)
        self.inapoi.setAccessibleName("Înapoi la toate zonele")
        self.inapoi.setToolTip("Toate zonele (Esc)")
        self.inapoi.clicked.connect(lambda: self.zona_aleasa.emit(None))
        self.nume_zona = tema.eticheta(px=19, greutate=Greutate.DemiBold)
        self.durata_zona = tema.eticheta(px=19, greutate=Greutate.DemiBold)
        rand.addWidget(self.inapoi)
        rand.addWidget(self.nume_zona, 1)
        rand.addWidget(self.durata_zona)
        d.addLayout(rand)
        d.addSpacing(6)
        self.cifre_zona = tema.eticheta(px=14, culoare=tema.CERNEALA_2, pe_randuri=True)
        d.addWidget(self.cifre_zona)
        d.addSpacing(10)
        self.opriri = ListaOpriri()
        self.opriri.oprire_sub_mouse.connect(self.oprire_sub_mouse)
        self.derulare_opriri = Derulare(self.opriri)
        d.addWidget(self.derulare_opriri)
        c.addWidget(self.detaliu)

        c.addSpacing(16)
        self.nota = tema.eticheta(px=14, culoare=tema.ALERTA, pe_randuri=True)
        self.nota.setContentsMargins(0, 0, 0, 12)
        c.addWidget(self.nota)
        self.principal = Buton("Fă planul", "principal", inalt=48)
        self.principal.clicked.connect(lambda: self.actiune.emit(self._actiune))
        c.addWidget(self.principal)
        self.secundar = Buton("Exportă fișa de livrare", "text", inalt=36)
        self.secundar.clicked.connect(lambda: self.actiune.emit("exporta"))
        self.gol_secundar = W.QWidget()
        s = W.QVBoxLayout(self.gol_secundar)
        s.setContentsMargins(0, 8, 0, 0)
        s.addWidget(self.secundar, 0, Qt.AlignmentFlag.AlignHCenter)
        c.addWidget(self.gol_secundar)
        c.addStretch()
        self._actiune = "planifica"
        self._randuri_pentru = None

    def arata(self, plan: Planificare | None, orare: dict[str, Orar], plecare: datetime, zona: str | None,
              confirmat: datetime | None, nota: str, are_depozite: bool):
        self.titlu.setEnabled(are_depozite)
        self.titlu.setText(plan.depozit.nume if plan else "Se încarcă…" if are_depozite else "Niciun depozit")
        self.rezumat.setText(self._rezumat(plan, orare, plecare, confirmat))
        are_comenzi = bool(plan and plan.comenzi)
        zone = plan.zone if plan else []

        randuri = tuple((z.id, len(z.id_comenzi), id(plan.rute.get(z.id))) for z in zone)
        if randuri != self._randuri_pentru:
            self._randuri_pentru = randuri
            goleste(self.lista_zone)
            inainte = self.curieri          # ordinea la Tab: curieri, zone, butonul principal
            for i, z in enumerate(zone):
                ruta = plan.rute.get(z.id)
                detaliu = cu_numar(len(z.id_comenzi), "comandă", "comenzi")
                if ruta:
                    detaliu += f", {format_km(ruta.distanta_m)}"
                rand = RandZona(z.id, culoare_zona(i), detaliu, format_durata(ruta.durata_s) if ruta else "")
                rand.clicked.connect(lambda _=False, id_zona=z.id: self.zona_aleasa.emit(id_zona))
                adauga(self.lista_zone, rand)
                self.setTabOrder(inainte, rand)
                inainte = rand
        self.derulare_zone.setVisible(bool(zone))
        self.derulare_zone.updateGeometry()
        self.curieri.setEnabled(are_comenzi)

        aleasa = next(((i, z) for i, z in enumerate(zone) if z.id == zona), None)
        self.ansamblu.setVisible(aleasa is None)
        self.detaliu.setVisible(aleasa is not None)
        if aleasa:
            i, z = aleasa
            ruta = plan.rute.get(z.id)
            dupa_id = {c.id: c for c in plan.comenzi}
            self.nume_zona.setText(f"Zona {z.id}")
            self.durata_zona.setText(format_durata(ruta.durata_s) if ruta else "")
            cifre = cu_numar(len(z.id_comenzi), "oprire", "opriri")
            if ruta:
                cifre += (f", {format_km(ruta.distanta_m)}. Urcă {ruta.urcare_m:.0f} m în total, "
                          f"cu o pantă medie de {format_nr(ruta.panta_medie_pct)}%.")
            self.cifre_zona.setText(cifre)
            self.opriri.arata(orare.get(z.id), [dupa_id[c] for c in z.id_comenzi if c in dupa_id], culoare_zona(i), plecare)
            self.derulare_opriri.updateGeometry()

        self.nota.setText(nota)
        self.nota.setVisible(bool(nota))
        if not plan or not plan.rute:
            self._actiune, text = "planifica", "Fă planul" if not zone else "Calculează rutele"
        elif not confirmat:
            self._actiune, text = "confirma", "Confirmă planul"
        else:
            self._actiune, text = "exporta", "Exportă fișa de livrare"
        self.principal.setText("Se calculează…" if self.principal.lucreaza else text)
        self.principal.setEnabled(are_comenzi)
        self.principal.setVisible(are_comenzi or not plan)
        self.gol_secundar.setVisible(self._actiune == "confirma")

    @staticmethod
    def _rezumat(plan, orare, plecare, confirmat) -> str:
        if plan is None:
            return ""
        n = len(plan.comenzi)
        if not n:
            return "Niciun colet de livrat de aici. Alege alt depozit."
        text = cu_numar(n, "comandă de livrat", "comenzi de livrat")
        if not orare:
            return text + "."
        intoarcere = plecare + timedelta(seconds=max(o.durata_s for o in orare.values()))
        total = sum(r.distanta_m for r in plan.rute.values())
        if confirmat:
            text = f"Plan confirmat la {confirmat:%H:%M}. " + text
        return f"{text}, {format_km(total)} în total. Ultimul curier se întoarce la {intoarcere:%H:%M}."

    def evidentiaza(self, oprire: str | None, deruleaza: bool = False):
        self.opriri.evidentiaza(oprire)
        if deruleaza and oprire and self.detaliu.isVisible():
            i = next((i for i, r in enumerate(self.opriri.randuri) if r[2] == oprire), None)
            if i is not None:
                self.derulare_opriri.ensureVisible(0, int((i + 0.5) * ListaOpriri.RAND), 0, 60)


# ================================================================ depozitele


class PanouDepozite(PanouStanga):
    depozit_ales = Signal(str)
    planifica_aici = Signal()
    punct_scris = Signal(float, float)
    inaltime_schimbata = Signal()        # a apărut un răspuns sub câmp, panoul are nevoie de loc

    def __init__(self, scena: Scena):
        super().__init__(scena)
        c = self.coloana
        c.addWidget(tema.eticheta("Depozite", 25, Greutate.DemiBold))
        c.addSpacing(8)
        self.lista = W.QVBoxLayout()
        self.lista.setSpacing(2)
        c.addLayout(self.lista)
        c.addSpacing(14)
        self.planifica = Buton("Planifică de aici", "principal", inalt=48)
        self.planifica.clicked.connect(self.planifica_aici)
        c.addWidget(self.planifica)
        c.addSpacing(26)
        c.addWidget(tema.eticheta("Care e cel mai aproape?", 19, Greutate.DemiBold))
        c.addSpacing(4)
        c.addWidget(tema.eticheta("Apasă pe hartă unde e adresa sau scrie coordonatele ei.", 14,
                                  culoare=tema.CERNEALA_2, pe_randuri=True))
        c.addSpacing(10)
        self.camp = Camp("45,7537, 21,2257")
        self.camp.setAccessibleName("Latitudine și longitudine")
        self.camp.returnPressed.connect(self._citeste)
        c.addWidget(self.camp)
        self.raspuns = tema.eticheta(px=15, greutate=Greutate.DemiBold, pe_randuri=True)
        self.raspuns.setContentsMargins(2, 12, 0, 0)
        self.raspuns.hide()
        c.addWidget(self.raspuns)
        c.addStretch()

    def arata(self, depozite: list[Depozit], numar_comenzi: dict[str, int | None], ales: str | None):
        goleste(self.lista)
        inainte = None
        for d in depozite:
            n = numar_comenzi.get(d.id)
            rand = RandMeniu(d.nume, "" if n is None else cu_numar(n, "comandă", "comenzi"), d.adresa, d.id == ales)
            rand.clicked.connect(lambda _=False, id_d=d.id: self.depozit_ales.emit(id_d))
            adauga(self.lista, rand)
            if inainte:
                self.setTabOrder(inainte, rand)
            inainte = rand
        if not depozite:
            adauga(self.lista, tema.eticheta("Baza de date nu are niciun depozit.", 14, culoare=tema.ALERTA, pe_randuri=True))
        if inainte:
            self.setTabOrder(inainte, self.planifica)
        self.planifica.setEnabled(bool(ales and numar_comenzi.get(ales)))

    def _citeste(self):
        """Acceptă „45.7537, 21.2257” (cum le copiază Google Maps) și varianta cu virgulă zecimală."""
        import re
        numere = re.findall(r"-?\d+(?:[.,]\d+)?", self.camp.text())
        try:
            lat, lon = (float(n.replace(",", ".")) for n in numere)
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
        except ValueError:
            self.raspunde("Scrie latitudinea și longitudinea, de exemplu 45,7537, 21,2257.", eroare=True)
            return
        self.punct_scris.emit(lat, lon)

    def pune_punct(self, lat: float, lon: float):
        self.camp.setText(f"{lat:.5f}, {lon:.5f}".replace(".", ","))

    def raspunde(self, text: str, eroare: bool = False):
        self.raspuns.setText(text)
        tema.coloreaza_eticheta(self.raspuns, tema.ALERTA if eroare else tema.CERNEALA)
        self.raspuns.setVisible(bool(text))
        self.inaltime_schimbata.emit()


# ================================================================== comenzile

_COLOANE = ("Comandă", "Adresă", "Zonă", "Oprire", "Ajunge la", "Stare")
_SORTARE = Qt.ItemDataRole.UserRole
_CULOARE = Qt.ItemDataRole.UserRole + 1
_ID = Qt.ItemDataRole.UserRole + 2


class _ModelComenzi(QtCore.QAbstractTableModel):
    def __init__(self):
        super().__init__()
        self.randuri: list[tuple[str, list[str], list, str | None]] = []     # (id, texte, chei de sortare, culoare)

    def pune(self, randuri):
        self.beginResetModel()
        self.randuri = randuri
        self.endResetModel()

    def rowCount(self, parinte=QtCore.QModelIndex()):
        return 0 if parinte.isValid() else len(self.randuri)

    def columnCount(self, parinte=QtCore.QModelIndex()):
        return 0 if parinte.isValid() else len(_COLOANE)

    def headerData(self, i, orientare, rol=Qt.ItemDataRole.DisplayRole):
        if orientare == Qt.Orientation.Horizontal and rol == Qt.ItemDataRole.DisplayRole:
            return _COLOANE[i]
        return None

    def data(self, index, rol=Qt.ItemDataRole.DisplayRole):
        id_comanda, texte, chei, culoare = self.randuri[index.row()]
        if rol == Qt.ItemDataRole.DisplayRole:
            return texte[index.column()]
        return {_SORTARE: chei[index.column()], _CULOARE: culoare, _ID: id_comanda}.get(rol)


class _RandComanda(W.QStyledItemDelegate):
    def paint(self, p, optiune, index):
        p.save()
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        r = QtCore.QRectF(optiune.rect)
        S = W.QStyle.StateFlag
        ales = bool(optiune.state & S.State_Selected)
        tabel = optiune.widget
        if ales or getattr(tabel, "rand_sub_mouse", -1) == index.row():
            forma = QtGui.QPainterPath()
            forma.addRoundedRect(QtCore.QRectF(0, r.y() + 1, tabel.viewport().width(), r.height() - 2), 12, 12)
            p.setClipRect(r)
            p.fillPath(forma, cu_alfa(tema.CERNEALA, 0.12 if ales else 0.06))
        zona = r.adjusted(14, 0, -10, 0)
        text = index.data() or ""
        culoare = index.data(_CULOARE)
        if index.column() == 2 and culoare:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QtGui.QColor(culoare))
            p.drawRoundedRect(QtCore.QRectF(zona.x(), r.center().y() - 9, 5, 19), 2.5, 2.5)
            zona.adjust(14, 0, 0, 0)
        tare = index.column() in (1, 4)
        tema.scrie(p, zona, text, 15, Greutate.DemiBold if tare else Greutate.Normal,
                   tema.CERNEALA if tare else tema.CERNEALA_2)
        p.restore()

    def sizeHint(self, optiune, index):
        return QtCore.QSize(80, 42)


class _TabelComenzi(W.QTableView):
    def __init__(self):
        super().__init__()
        self.rand_sub_mouse = -1
        self.setMouseTracking(True)
        self.setItemDelegate(_RandComanda(self))
        self.setShowGrid(False)
        self.setFrameShape(W.QFrame.Shape.NoFrame)
        self.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setVerticalScrollMode(W.QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(42)
        self.setTabKeyNavigation(False)
        self.setSortingEnabled(True)
        antet = self.horizontalHeader()
        antet.setHighlightSections(False)
        antet.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        antet.setFixedHeight(38)
        antet.setFont(tema.font(14))
        self.setStyleSheet(
            "QTableView { background: transparent; outline: 0; }"
            f"QHeaderView, QHeaderView::section {{ background: transparent; border: 0; color: {tema.CERNEALA_2}; }}"
            "QHeaderView::section { padding-left: 14px; border-bottom: 1px solid rgba(7, 48, 31, 0.16); }"
            "QHeaderView::section:hover { color: #07301F; }")

    def _sub_mouse(self, rand: int):
        if rand != self.rand_sub_mouse:
            self.rand_sub_mouse = rand
            self.viewport().update()

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        self._sub_mouse(self.indexAt(event.position().toPoint()).row())

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._sub_mouse(-1)


class PanouComenzi(Sticla):
    comanda_aleasa = Signal(str)

    def __init__(self, scena: Scena):
        super().__init__(scena, alb=0.78)
        c = W.QVBoxLayout(self)
        c.setContentsMargins(22, 18, 22, 16)
        c.setSpacing(10)
        sus = W.QHBoxLayout()
        self.titlu = tema.eticheta("Comenzi", 25, Greutate.DemiBold)
        sus.addWidget(self.titlu, 1)
        self.cautare = Camp("Adresă, număr sau stare", "cautare")
        self.cautare.setFixedWidth(300)
        self.cautare.setAccessibleName("Caută comenzi")
        self.cautare.textChanged.connect(self._filtreaza)
        sus.addWidget(self.cautare)
        c.addLayout(sus)
        self.model = _ModelComenzi()
        self.filtru = QtCore.QSortFilterProxyModel(self)
        self.filtru.setSourceModel(self.model)
        self.filtru.setSortRole(_SORTARE)
        self.filtru.setFilterKeyColumn(-1)
        self.filtru.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.tabel = _TabelComenzi()
        self.tabel.setAccessibleName("Comenzi")
        self.tabel.setModel(self.filtru)
        self.tabel.sortByColumn(2, Qt.SortOrder.AscendingOrder)
        antet = self.tabel.horizontalHeader()
        antet.setSectionResizeMode(1, W.QHeaderView.ResizeMode.Stretch)
        for i, latime in ((0, 110), (2, 120), (3, 100), (4, 120), (5, 160)):
            antet.resizeSection(i, latime)
        self.tabel.clicked.connect(self._alege)
        self.tabel.activated.connect(self._alege)
        c.addWidget(self.tabel, 1)
        self.gol = tema.eticheta(px=16, culoare=tema.CERNEALA_2, pe_randuri=True)
        self.gol.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.gol.hide()
        c.addWidget(self.gol, 1)

    def arata(self, plan: Planificare | None, orare: dict[str, Orar], plecare: datetime):
        randuri = []
        zona_de = {cid: (i, z.id) for i, z in enumerate(plan.zone) for cid in z.id_comenzi} if plan else {}
        opriri = {o.comanda.id: o for orar in orare.values() for o in orar.opriri}
        for n, c in enumerate(plan.comenzi if plan else ()):
            i, zona = zona_de.get(c.id, (99, None))
            o = opriri.get(c.id)
            loc = i * 1000 + (o.numar if o else n)       # zona, apoi ordinea livrării
            randuri.append((
                c.id,
                [str(c.id), c.destinatie, f"Zona {zona}" if zona else "", str(o.numar) if o else "",
                 f"{plecare + timedelta(seconds=o.ajunge_s):%H:%M}" if o else "", STARI.get(c.stare, c.stare)],
                [int(c.id) if str(c.id).isdigit() else str(c.id), c.destinatie, loc, o.numar if o else 999,
                 o.ajunge_s if o else 1e9, STARI.get(c.stare, c.stare)],
                culoare_zona(i) if zona else None))
        self.model.pune(randuri)
        nume = f", {plan.depozit.nume}" if plan else ""
        self.titlu.setText(f"{cu_numar(len(randuri), 'comandă', 'comenzi')}{nume}")
        self._filtreaza()

    def _filtreaza(self):
        text = self.cautare.text().strip()
        self.filtru.setFilterFixedString(text)
        gol = self.filtru.rowCount() == 0
        self.tabel.setVisible(not gol)
        self.gol.setVisible(gol)
        self.gol.setText(f"Nicio comandă nu conține „{text}”." if text and self.model.randuri
                         else "Depozitul ales nu are comenzi.")

    def _alege(self, index):
        self.comanda_aleasa.emit(index.data(_ID))


# ============================================================ capsulele de sus


class Antet(Sticla):
    """Numele aplicației și starea modulelor echipei."""

    def __init__(self, scena: Scena, emblema: QtGui.QIcon):
        super().__init__(scena, raza=26)
        rand = W.QHBoxLayout(self)
        rand.setContentsMargins(18, 0, 8, 0)
        rand.setSpacing(10)
        semn = W.QLabel()
        semn.setPixmap(emblema.pixmap(QtCore.QSize(42, 23), 2.0))
        rand.addWidget(semn)
        rand.addWidget(tema.eticheta("EcoRoute", 20, Greutate.DemiBold), 1)
        self.module = Buton("Module", "text", inalt=34)
        self.module.setToolTip("Ce module ale echipei sunt conectate")
        rand.addWidget(self.module)


class Navigare(Sticla):
    def __init__(self, scena: Scena, pagini: list[str]):
        super().__init__(scena, raza=26)
        rand = W.QHBoxLayout(self)
        rand.setContentsMargins(4, 4, 4, 4)
        self.comutator = Comutator(pagini)
        self.comutator.setAccessibleName("Pagini")
        rand.addWidget(self.comutator)


class Vremea(_CuFocus, Sticla):
    """Vremea de acum și, mai ales, ce face ea cu timpul pe traseu."""

    apasata = Signal()

    def __init__(self, scena: Scena):
        super().__init__(scena, raza=26)
        self.grade, self.cer, self.efect, self.rea = "", "Se încarcă vremea", "", False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName("Vremea")

    def arata(self, grade: str, cer: str, efect: str, rea: bool):
        self.grade, self.cer, self.efect, self.rea = grade, cer, efect, rea
        self.setAccessibleDescription(f"{grade} {cer}, {efect}")
        self.update()

    def latime(self) -> int:
        def masoara(text, px, greutate):
            return QtGui.QFontMetricsF(tema.font(px, greutate)).horizontalAdvance(text)
        text = max(masoara(self.cer, 15, Greutate.DemiBold), masoara(self.efect, 13, Greutate.Normal))
        return round(20 + (masoara(self.grade, 26, Greutate.DemiBold) + 14 if self.grade else 0) + text + 22)

    def mouseReleaseEvent(self, event):
        if self.rect().contains(event.position().toPoint()):
            self.apasata.emit()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.apasata.emit()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        x = 20.0
        if self.grade:
            x += tema.scrie(p, QtCore.QRectF(x, 0, 90, self.height() + 1), self.grade, 26, Greutate.DemiBold) + 14
        lat = self.width() - x - 10
        if self.efect:
            tema.scrie(p, QtCore.QRectF(x, 7, lat, 20), self.cer, 15, Greutate.DemiBold)
            tema.scrie(p, QtCore.QRectF(x, 26, lat, 18), self.efect, 13,
                       culoare=tema.ALERTA if self.rea else tema.CERNEALA_2)
        else:
            tema.scrie(p, QtCore.QRectF(x, 0, lat, self.height()), self.cer, 15, Greutate.DemiBold)
        if _are_focus_vizibil(self):
            _inel_focus(p, QtCore.QRectF(self.rect()), 26)


class ControaleHarta(Sticla):
    def __init__(self, scena: Scena, cu_strat_web: bool):
        super().__init__(scena, raza=24)
        c = W.QVBoxLayout(self)
        c.setContentsMargins(5, 5, 5, 5)
        c.setSpacing(1)
        self.butoane: dict[str, Buton] = {}
        for nume, text, ajutor in (("plus", "Mărește", "Mărește (+)"), ("minus", "Micșorează", "Micșorează (−)"),
                                   ("incadreaza", "Încadrează", "Arată tot (0)"),
                                   ("straturi", "Schimbă harta", "Schimbă între harta desenată și OpenStreetMap (M)")):
            if nume == "straturi" and not cu_strat_web:
                continue
            b = Buton(fel="text", icoana=nume, inalt=38)
            b.setAccessibleName(text)
            b.setToolTip(ajutor)
            self.butoane[nume] = b
            c.addWidget(b)


class Mesaj(Sticla):
    """Un mesaj scurt, sus pe hartă. Dispare singur; cele cu buton stau mai mult."""

    def __init__(self, scena: Scena):
        super().__init__(scena, raza=24, alb=0.86)
        rand = W.QHBoxLayout(self)
        rand.setContentsMargins(20, 6, 8, 6)
        rand.setSpacing(12)
        self.text = tema.eticheta(px=15, greutate=Greutate.DemiBold)
        self.buton = Buton(" ", "simplu", inalt=34)
        self.inchide = Buton(fel="text", icoana="inchide", inalt=34)
        self.inchide.setAccessibleName("Închide mesajul")
        self.inchide.clicked.connect(self.hide)
        for w in (self.text, self.buton, self.inchide):
            rand.addWidget(w)
        self._la_buton = None
        self.buton.clicked.connect(self._apasat)
        self._timer = QtCore.QTimer(self, singleShot=True, timeout=self.hide)
        self.centru = 0
        self.sus = 0
        self.hide()

    def arata(self, text: str, eroare: bool = False, buton: str = "", la_buton=None):
        self.text.setText(QtGui.QFontMetrics(self.text.font()).elidedText(text, Qt.TextElideMode.ElideRight, 560))
        self.text.setToolTip(text if len(text) > 70 else "")
        tema.coloreaza_eticheta(self.text, tema.ALERTA if eroare else tema.CERNEALA)
        self.buton.setText(buton)
        self.buton.setVisible(bool(buton))
        self._la_buton = la_buton
        self.layout().activate()
        self.resize(self.layout().totalSizeHint())
        self.aseaza()
        self.raise_()
        self.show()
        self._timer.start(12000 if eroare or buton else 5000)

    def aseaza(self):
        self.move(round(self.centru - self.width() / 2), self.sus)

    def _apasat(self):
        self.hide()
        if self._la_buton:
            self._la_buton()
