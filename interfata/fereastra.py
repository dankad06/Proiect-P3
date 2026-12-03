"""Fereastra principală EcoRoute Dispatcher.

Fereastra nu știe nimic despre PostGIS, NetworkX sau K-Means: primește cele trei
implementări din `servicii.py` și le apelează prin metodele din `contracte.py`.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

from . import __version__, config, export, meteo, servicii
from .componente import (ACCENT, ACCENT_VIU, ASSETS, ICON, TEXT_2, ButonAnimat, Cip, ElementZona, Fundal, Indicator,
                         IndicatorSelectie, Kpi, Lucrator, Notificare, PaginiAnimate, Pastila, UmbraRapida, ProfilAltitudine, RandGrup, StareModul, Stepper, Sticla, Tabel, buton,
                         card, icoana, imagine_icoana, meniu_sticla, separator, text_label, titlu_card)
from .contracte import Grupare, Planificare, Rutare, SursaDate
from .harta import creeaza_harta, culoare_zona
from .qt import QtCore, QtGui, QtWidgets as W

Qt = QtCore.Qt

PAGINI = [
    ("Hartă și rute", "harta"),
    ("Comenzi", "colet"),
    ("Depozite", "depozit"),
    ("Zone de livrare", "zone"),
    ("Module echipă", "puzzle"),
]
STARI = {
    "neplanificata": ("Neplanificată", "#8e8e93"),
    "alocata": ("Alocată", "#34c759"),
    "in_traseu": ("În traseu", "#007aff"),
    "livrata": ("Livrată", "#00a6a0"),
}
GRI = "#8e8e93"
LATIME_COMPACTA = 1320   # sub această lățime, bara laterală rămâne doar cu iconițe


def _distanta_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


def _goleste(layout: W.QLayout):
    while layout.count():
        element = layout.takeAt(0)
        if element.widget():
            element.widget().deleteLater()
        elif element.layout():
            _goleste(element.layout())


class FereastraDispecerat(W.QMainWindow):
    def __init__(self, sursa: SursaDate | None = None, rutare: Rutare | None = None, grupare: Grupare | None = None):
        super().__init__()
        self.sursa = sursa or servicii.sursa_date()
        self.rutare = rutare or servicii.rutare()
        self.grupare = grupare or servicii.grupare()

        self.depozite = []
        self.plan: Planificare | None = None
        self.meteo_curenta: meteo.Meteo | None = None
        self.zona_activa: str | None = None
        self.compact: bool | None = None
        self._lucratori: set[Lucrator] = set()
        self._grupuri_comenzi: list[tuple[RandGrup | None, list]] = []

        self.setWindowTitle("EcoRoute Dispatcher · EcoSpeed Courier")
        self.setWindowIcon(QtGui.QIcon(str(ASSETS / "emblema.svg")))
        self._potriveste_pe_ecran()
        stil = (ASSETS / "stil.qss").read_text(encoding="utf-8")
        self.setStyleSheet(stil.replace("ICON_CHEVRON", (ASSETS / "chevron.svg").as_posix()))

        radacina = Fundal()
        self.setCentralWidget(radacina)
        exterior = W.QVBoxLayout(radacina)
        exterior.setContentsMargins(14, 12, 14, 14)
        exterior.setSpacing(12)
        exterior.addWidget(self._bara_sus())

        corp = W.QHBoxLayout()
        corp.setSpacing(0)  # distanța față de bara laterală vine din marginea paginii (loc pentru umbre)
        corp.addWidget(self._navigatie())
        self.pagini = PaginiAnimate()
        for constructor in (self._pagina_harta, self._pagina_comenzi, self._pagina_depozite,
                            self._pagina_zone, self._pagina_module):
            self.pagini.addWidget(self._pagina(constructor))
        corp.addWidget(self.pagini, 1)
        exterior.addLayout(corp, 1)

        self.status = Notificare(radacina)

        self.butoane_nav.idClicked.connect(lambda _: self._pozitioneaza_indicator(animat=True))
        self.butoane_nav.idClicked.connect(self.pagini.setCurrentIndex)
        self.butoane_nav.button(0).setChecked(True)
        self._aplica_compact(self.width() < LATIME_COMPACTA)
        self._era_maximizata = False
        QtGui.QShortcut(QtGui.QKeySequence(Qt.Key.Key_F11), self, activated=self._comuta_ecran_complet)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+Q"), self, activated=self.close)

        self.timer_meteo = QtCore.QTimer(self, interval=10 * 60 * 1000, timeout=self._cere_meteo)
        self.timer_meteo.start()
        self._incarca_depozite()
        self._cere_meteo()

    # ================================================================ fereastra

    def _potriveste_pe_ecran(self):
        """Fereastra încape în spațiul liber al ecranului, cu tot cu bara de titlu Windows.

        O fereastră mai mare decât ecranul (ex. 1440 × 900 pe un laptop cu scalare 150 %) e pusă de
        Windows cu bara de titlu în afara ecranului: dispar butoanele de închidere / maximizare și
        marginile de redimensionare.
        """
        ecran = (self.screen() or W.QApplication.primaryScreen()).availableGeometry()
        latime = min(1440, ecran.width() - 48)
        inaltime = min(900, ecran.height() - 80)  # ~32 px bara de titlu + aer
        self.setMinimumSize(min(1000, latime), min(640, inaltime))
        self.resize(latime, inaltime)
        self.move(ecran.x() + (ecran.width() - latime) // 2,
                  ecran.y() + max(0, (ecran.height() - inaltime - 32) // 2))
        self.ecran_mic = ecran.width() < 1280 or ecran.height() < 780

    def _comuta_ecran_complet(self):
        """F11: ecran complet și înapoi."""
        if self.isFullScreen():
            if self._era_maximizata:
                self.showMaximized()
            else:
                self.showNormal()
        else:
            self._era_maximizata = self.isMaximized()
            self.showFullScreen()

    def afiseaza(self):
        """Pe ecrane mici pornește maximizată, altfel ca fereastră normală, centrată."""
        if self.ecran_mic:
            self.showMaximized()
        else:
            self.show()
        self.butoane_nav.checkedButton().setFocus()  # nu pe selectorul de depozit, care s-ar încadra cu verde

    # ================================================================ structura

    def _bara_sus(self):
        bara = Sticla(raza=20, opacitate=0.6)
        bara.setFixedHeight(58)
        row = W.QHBoxLayout(bara)
        row.setContentsMargins(16, 0, 12, 0)
        row.setSpacing(10)
        logo = W.QLabel()
        logo.setPixmap(self.windowIcon().pixmap(QtCore.QSize(46, 26), 2.0))
        row.addWidget(logo)
        nume = W.QHBoxLayout()
        nume.setSpacing(5)
        nume.addWidget(text_label("EcoRoute", "produs"))
        nume.addWidget(text_label("Dispatcher", "produsSecundar"))
        row.addLayout(nume)
        row.addSpacing(10)
        linie = separator(vertical=True)
        linie.setFixedHeight(26)
        row.addWidget(linie)
        row.addSpacing(6)
        row.addWidget(imagine_icoana("pin", ACCENT, 18))
        self.selector = W.QComboBox()
        self.selector.setObjectName("selectorDepozit")
        self.selector.setAccessibleName("Depozit")
        self.selector.setToolTip("Depozitul pentru care planifici livrările")
        self.selector.setCursor(Qt.CursorShape.PointingHandCursor)
        self.selector.currentIndexChanged.connect(self._schimba_depozit)
        row.addWidget(self.selector)
        row.addStretch()
        self.pastila_meteo_sus = Cip("Vreme: se încarcă…", "vreme", TEXT_2)
        row.addWidget(self.pastila_meteo_sus)
        return bara

    def _navigatie(self):
        self.lateral = Sticla(raza=22, opacitate=0.5)
        nav = W.QVBoxLayout(self.lateral)
        nav.setContentsMargins(10, 14, 10, 14)
        nav.setSpacing(4)
        self.butoane_nav = W.QButtonGroup(self)
        self.indicator_nav = IndicatorSelectie(self.lateral)
        for index, (titlu, simbol) in enumerate(PAGINI):
            b = ButonAnimat(titlu, raza=12)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setProperty("titlu", titlu)
            b.setAccessibleName(titlu)
            icon = icoana(simbol, ICON)
            icon.addPixmap(icoana(simbol, ACCENT).pixmap(QtCore.QSize(20, 20), 2.0),
                           QtGui.QIcon.Mode.Normal, QtGui.QIcon.State.On)
            b.setIcon(icon)
            b.setIconSize(QtCore.QSize(20, 20))
            self.butoane_nav.addButton(b, index)
            nav.addWidget(b)

        nav.addSpacing(18)
        self.sectiune_module = W.QWidget()
        sm = W.QVBoxLayout(self.sectiune_module)
        sm.setContentsMargins(0, 0, 0, 0)
        sm.setSpacing(2)
        sm.addWidget(text_label("STARE MODULE", "sectiuneNav"))
        self.pastile_module = {}
        for cheie, nume in (("m1", "1 · Baze de date"), ("m2", "2 · Grafuri"), ("m3", "3 · Clustering"),
                            ("m4", "4 · Interfață & API")):
            rand = StareModul(nume)
            self.pastile_module[cheie] = rand
            sm.addWidget(rand)
        nav.addWidget(self.sectiune_module)
        self._actualizeaza_stare_module()

        nav.addStretch()
        return self.lateral

    def _aplica_compact(self, compact: bool):
        """Sub ~1320 px, bara laterală păstrează doar iconițele, ca hărții să-i rămână loc."""
        if compact == self.compact:
            return
        self.compact = compact
        self.lateral.setFixedWidth(64 if compact else 224)
        for b in self.butoane_nav.buttons():
            titlu = b.property("titlu")
            b.setText("" if compact else titlu)
            b.setToolTip(titlu if compact else "")
        self.sectiune_module.setVisible(not compact)

    def _pozitioneaza_indicator(self, animat: bool = False):
        buton = self.butoane_nav.checkedButton()
        if buton is not None:
            self.indicator_nav.muta_la(buton.geometry(), animat)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "lateral"):
            self._aplica_compact(self.width() < LATIME_COMPACTA)
            QtCore.QTimer.singleShot(0, self._pozitioneaza_indicator)

    def showEvent(self, event):
        super().showEvent(event)
        QtCore.QTimer.singleShot(0, self._pozitioneaza_indicator)

    def _pagina(self, constructor):
        scroll = W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(W.QFrame.Shape.NoFrame)
        pagina = W.QWidget()
        pagina.setObjectName("pagina")
        layout = W.QVBoxLayout(pagina)
        # Margini generoase: un widget își desenează copiii doar în propriul dreptunghi, deci umbrele
        # cardurilor de la margine ar fi tăiate drept dacă nu au loc aici.
        layout.setContentsMargins(16, 0, 16, 26)
        layout.setSpacing(14)
        constructor(layout)
        scroll.setWidget(pagina)
        return scroll

    def _antet_pagina(self, layout, titlu, descriere, dreapta: list[W.QWidget] = ()):
        row = W.QHBoxLayout()
        row.setSpacing(10)
        col = W.QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(text_label(titlu, "titluPagina"))
        eticheta = text_label(descriere, "descriere", wrap=True)
        col.addWidget(eticheta)
        row.addLayout(col, 1)
        for w in dreapta:
            row.addWidget(w, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(row)
        return eticheta

    # ============================================================ pagina hartă

    def _pagina_harta(self, layout):
        self.nr_curieri = Stepper("Curieri")
        self.nr_curieri.setRange(1, len(config.CULORI_ZONE))
        self.nr_curieri.setValue(config.NR_CURIERI)
        self.nr_curieri.setToolTip("Numărul de curieri: comenzile se împart în tot atâtea zone.")
        self.btn_grupeaza = buton("Grupează", "grup")
        self.btn_grupeaza.setToolTip("Modulul 3: împarte comenzile depozitului pe curieri (zone).")
        self.btn_grupeaza.clicked.connect(lambda: self._planifica(rute=False, regrupeaza=True))
        self.btn_ruta = buton("Optimizează", "ruta")
        self.btn_ruta.setToolTip("Modulul 2: recalculează rutele zonelor existente (A*, cost distanță + pantă + vreme).")
        self.btn_ruta.clicked.connect(lambda: self._planifica(rute=True, regrupeaza=False))
        self.btn_export = buton("Export", "export")
        meniu = meniu_sticla(self.btn_export)
        meniu.addAction("Fișă de livrare HTML…", lambda: self._exporta("html"))
        meniu.addAction("Fișă de livrare PDF…", lambda: self._exporta("pdf"))
        self.btn_export.setMenu(meniu)
        self.btn_planifica = buton("Planifică", "magie", "principal", "#ffffff")
        self.btn_planifica.setToolTip("Grupează comenzile pe curieri și calculează câte o rută pentru fiecare.")
        self.btn_planifica.clicked.connect(lambda: self._planifica(rute=True, regrupeaza=True))
        self._stralucire = UmbraRapida(self.btn_planifica, 18, "#1f9640", blur=14, dy=5, alfa=110)
        self.btn_planifica.setGraphicsEffect(self._stralucire)
        self.subtitlu_harta = self._antet_pagina(
            layout, "Hartă și rute", "",
            [self.nr_curieri, self.btn_grupeaza, self.btn_ruta, self.btn_export, self.btn_planifica])

        kpi = W.QHBoxLayout()
        kpi.setSpacing(12)
        self.ind_plan = {
            "comenzi": Kpi("colet", "Comenzi", ("#4ade80", "#16a34a")),
            "zone": Kpi("grup", "Zone / curieri", ("#d08cff", "#9b40e8")),
            "dist": Kpi("ruta", "Distanță totală", ("#5ab4ff", "#0a6cf0")),
            "timp": Kpi("ceas", "Cel mai lung traseu", ("#ffbd4a", "#f27b00")),
        }
        for k in self.ind_plan.values():
            kpi.addWidget(k, 1)
        layout.addLayout(kpi)

        corp = W.QHBoxLayout()
        corp.setSpacing(14)
        stanga = W.QVBoxLayout()
        stanga.setSpacing(14)

        harta_card, h = card((8, 8, 8, 6), 6, umbra=False, raza=24)
        self.harta = creeaza_harta()
        h.addWidget(self.harta, 1)
        h.addLayout(self._legenda())
        harta_card.setMinimumHeight(340)
        stanga.addWidget(harta_card, 3)

        comenzi_card, c = card((16, 14, 16, 8), 6)
        titlu = titlu_card("Comenzi", "colet")
        self.rezumat_comenzi = text_label("", "mic")
        titlu.insertWidget(2, self.rezumat_comenzi)
        toate = buton("Toate comenzile", "sageata", "mic")
        toate.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        toate.clicked.connect(lambda: self.butoane_nav.button(1).click())
        titlu.addWidget(toate)
        c.addLayout(titlu)
        self.tabel_comenzi = Tabel(["Comandă", "Destinație", "Zonă", "ETA", "Stare"],
                                   "Alege un depozit din bara de sus.", extinsa=1)
        self.tabel_comenzi.setMinimumHeight(190)
        c.addWidget(self.tabel_comenzi, 1)
        stanga.addWidget(comenzi_card, 2)
        corp.addLayout(stanga, 3)

        dreapta = W.QVBoxLayout()
        dreapta.setSpacing(14)
        dreapta.setContentsMargins(0, 0, 0, 0)
        # Coloana din dreapta e doar un layout, nu un widget-container, ca umbrele cardurilor să nu fie tăiate.
        for card_dreapta, intindere in ((self._card_ruta(), 0), (self._card_zone(), 1), (self._card_meteo(), 0)):
            card_dreapta.setMinimumWidth(300)
            card_dreapta.setMaximumWidth(372)
            dreapta.addWidget(card_dreapta, intindere)
        corp.addLayout(dreapta, 1)
        layout.addLayout(corp, 1)

    def _legenda(self):
        row = W.QHBoxLayout()
        row.setContentsMargins(10, 2, 10, 2)
        row.setSpacing(6)
        for text, culoare, forma in (("Depozit", ACCENT, "cerc"), ("Comandă", GRI, "punct"), ("Rută", ACCENT_VIU, "linie")):
            simbol = W.QLabel()
            if forma == "linie":
                simbol.setFixedSize(16, 4)
                simbol.setStyleSheet(f"background: {culoare}; border-radius: 2px;")
            else:
                d = 12 if forma == "cerc" else 9
                simbol.setFixedSize(d, d)
                simbol.setStyleSheet(f"background: {culoare}; border-radius: {d // 2}px; border: 2px solid white;")
            row.addWidget(simbol)
            row.addWidget(text_label(text, "mic"))
            row.addSpacing(10)
        row.addStretch()
        tip = ("OpenStreetMap · hartă interactivă" if getattr(self.harta, "ESTE_INTERACTIVA", False)
               else "Hartă offline · străzi OpenStreetMap din cache-ul modulului 1")
        row.addWidget(text_label(tip, "mic"))
        return row

    def _card_ruta(self):
        panel, p = card((18, 12, 18, 10), 8)
        self.card_ruta = panel
        titlu = titlu_card("Rută", "ruta")
        self.ruta_eticheta = Pastila("negenerată", GRI)
        titlu.addWidget(self.ruta_eticheta)
        p.addLayout(titlu)
        grila = W.QGridLayout()
        grila.setHorizontalSpacing(14)
        grila.setVerticalSpacing(10)
        self.ind_eta = Indicator("ceas", "Cel mai lung traseu")
        self.ind_dist = Indicator("ruta", "Distanță")
        self.ind_urcare = Indicator("munte", "Urcare")
        self.ind_panta = Indicator("panta", "Pantă medie")
        grila.addWidget(self.ind_eta, 0, 0)
        grila.addWidget(self.ind_dist, 0, 1)
        grila.addWidget(self.ind_urcare, 1, 0)
        grila.addWidget(self.ind_panta, 1, 1)
        p.addLayout(grila)
        self.profil = ProfilAltitudine(inaltime=52)
        p.addWidget(self.profil)
        return panel

    def _card_zone(self):
        panel, p = card((14, 12, 14, 12), 8)
        titlu = titlu_card("Zone", "zone")
        self.detaliu_zone = text_label("", "mic")
        titlu.addWidget(self.detaliu_zone)
        p.addLayout(titlu)
        self.lista_zone = W.QVBoxLayout()
        self.lista_zone.setSpacing(6)
        p.addLayout(self.lista_zone)
        p.addStretch()
        return panel

    def _card_meteo(self):
        panel, p = card((18, 12, 18, 14), 8)
        panel.contur_nuanta = False
        self.card_meteo = panel
        titlu = titlu_card("Vreme", "vreme")
        self.meteo_live = Pastila("—", GRI, punct=True)
        titlu.addWidget(self.meteo_live)
        p.addLayout(titlu)
        row = W.QHBoxLayout()
        row.setSpacing(12)
        self.meteo_icoana = imagine_icoana("vreme", "#ff9500", 40)
        row.addWidget(self.meteo_icoana)
        col = W.QVBoxLayout()
        col.setSpacing(0)
        self.meteo_temp = text_label("—°", "temperatura")
        self.meteo_desc = text_label("Se încarcă…", "mic", wrap=True)
        self.meteo_desc.setMaximumWidth(84)
        col.addWidget(self.meteo_temp)
        col.addWidget(self.meteo_desc)
        row.addLayout(col)
        row.addStretch()
        detalii = W.QGridLayout()
        detalii.setHorizontalSpacing(8)
        detalii.setVerticalSpacing(3)
        self.meteo_detalii = {}
        for i, (cheie, simbol, nume) in enumerate((("vant", "vant", "Vânt"), ("umid", "picatura", "Umiditate"),
                                                    ("prec", "ploaie", "Precipitații"))):
            detalii.addWidget(imagine_icoana(simbol, TEXT_2, 14), i, 0)
            detalii.addWidget(text_label(nume, "mic"), i, 1)
            valoare = text_label("—", "camp")
            valoare.setAlignment(Qt.AlignmentFlag.AlignRight)
            self.meteo_detalii[cheie] = valoare
            detalii.addWidget(valoare, i, 2)
        row.addLayout(detalii)
        p.addLayout(row)
        self.meteo_penalizare = text_label("Penalizare traseu: —", "nota", wrap=True)
        p.addWidget(self.meteo_penalizare)
        return panel

    # ========================================================== celelalte pagini

    def _pagina_comenzi(self, layout):
        self.cautare = W.QLineEdit()
        self.cautare.setObjectName("cautare")
        self.cautare.setPlaceholderText("Caută după ID sau adresă")
        self.cautare.setClearButtonEnabled(True)
        self.cautare.addAction(icoana("cautare", TEXT_2, 16), W.QLineEdit.ActionPosition.LeadingPosition)
        self.cautare.setAccessibleName("Caută comenzi")
        self.cautare.textChanged.connect(self._umple_tabel_toate)
        self.descriere_comenzi = self._antet_pagina(
            layout, "Comenzi", "Comenzile depozitului, grupate pe zone, în ordinea livrării.", [self.cautare])
        panel, p = card((16, 12, 16, 8), 6)
        self.tabel_toate = Tabel(["Ordine", "Comandă", "Destinație", "Coordonate", "ETA", "Stare"],
                                 "Alege un depozit din bara de sus.", extinsa=2)
        p.addWidget(self.tabel_toate, 1)
        layout.addWidget(panel, 1)

    def _pagina_depozite(self, layout):
        self._antet_pagina(layout, "Depozite", "Punctele de plecare ale curierilor, din baza de date (modulul 1).")
        self.grila_depozite = W.QGridLayout()
        self.grila_depozite.setSpacing(14)
        layout.addLayout(self.grila_depozite)

        cauta, c = card((20, 16, 20, 18), 12)
        c.addLayout(titlu_card("Cel mai apropiat depozit", "tinta", "interogare de proximitate în PostGIS"))
        row = W.QHBoxLayout()
        row.setSpacing(12)
        self.cauta_lat = W.QDoubleSpinBox(decimals=5, minimum=-90, maximum=90, value=config.CENTRU_HARTA[0])
        self.cauta_lon = W.QDoubleSpinBox(decimals=5, minimum=-180, maximum=180, value=config.CENTRU_HARTA[1])
        for nume, camp in (("Latitudine", self.cauta_lat), ("Longitudine", self.cauta_lon)):
            camp.setButtonSymbols(W.QAbstractSpinBox.ButtonSymbols.NoButtons)
            camp.setAccessibleName(nume)
            camp.setFixedWidth(150)
            col = W.QVBoxLayout()
            col.setSpacing(4)
            col.addWidget(text_label(nume, "etichetaCamp"))
            col.addWidget(camp)
            row.addLayout(col)
        b = buton("Caută", "tinta", "principal", "#ffffff")
        b.clicked.connect(self._cauta_depozit)
        row.addWidget(b, 0, Qt.AlignmentFlag.AlignBottom)
        row.addSpacing(16)
        rezultat = W.QVBoxLayout()
        rezultat.setSpacing(2)
        self.rezultat_cautare = text_label("", "rezultat")
        self.detaliu_cautare = text_label("Introdu coordonatele unei adrese (WGS84).", "mic", wrap=True)
        rezultat.addWidget(self.rezultat_cautare)
        rezultat.addWidget(self.detaliu_cautare)
        row.addLayout(rezultat, 1)
        c.addLayout(row)
        layout.addWidget(cauta)

        ansamblu, a = card((8, 8, 8, 8), 6, umbra=False, raza=24)
        self.harta_depozite = creeaza_harta()
        a.addWidget(self.harta_depozite, 1)
        ansamblu.setMinimumHeight(320)
        layout.addWidget(ansamblu, 1)

    def _pagina_zone(self, layout):
        self._antet_pagina(layout, "Zone de livrare",
                           "Câte o zonă pentru fiecare curier (modulul 3), cu ruta calculată de modulul 2.")
        self.zone_gol, g = card((24, 28, 24, 28), 8)
        g.addWidget(imagine_icoana("zone", ACCENT, 32), 0, Qt.AlignmentFlag.AlignHCenter)
        mesaj = text_label("Încă nu există zone. Apasă „Planifică” pe pagina „Hartă și rute”.", "descriere")
        mesaj.setAlignment(Qt.AlignmentFlag.AlignCenter)
        g.addWidget(mesaj)
        layout.addWidget(self.zone_gol)
        self.grila_zone = W.QGridLayout()
        self.grila_zone.setSpacing(14)
        layout.addLayout(self.grila_zone)
        layout.addStretch()

    def _pagina_module(self, layout):
        self._antet_pagina(layout, "Module echipă",
                           "Ce implementare folosește acum interfața pentru fiecare modul. Legătura se face "
                           "într-un singur loc: interfata/servicii.py (vezi interfata/README.md).")
        grila = W.QGridLayout()
        grila.setSpacing(14)
        info = [
            ("Modul 1", "Baze de date spațiale", "baza", "baza_date/", self.sursa, SursaDate, "sursa_date()",
             "depozite() · comenzi(id_depozit) · depozit_cel_mai_apropiat(lat, lon)"),
            ("Modul 2", "Analiză pe grafuri", "graf", "grafuri/", self.rutare, Rutare, "rutare()",
             "calculeaza_ruta(depozit, comenzi, id_zona, factor_meteo) → Ruta"),
            ("Modul 3", "Spatial Data Science", "zone", "ml/", self.grupare, Grupare, "grupare()",
             "grupeaza(comenzi, nr_curieri) → list[Zona]"),
        ]
        for i, (numar, titlu, simbol, folder, impl, protocol, functie, metode) in enumerate(info):
            demo = servicii.este_demo(impl)
            valid = isinstance(impl, protocol)
            panel, p = card((20, 18, 20, 18), 10)
            p.addLayout(self._antet_modul(numar, titlu, simbol))
            p.addWidget(Pastila("Date demo" if demo else "Conectat", "#ff9500" if demo else ACCENT_VIU, punct=True),
                        0, Qt.AlignmentFlag.AlignLeft)
            p.addSpacing(4)
            for eticheta, valoare, rol in (("Folder", folder, "cod"), ("Clasă folosită", type(impl).__name__, "cod"),
                                           ("Se leagă în", f"servicii.py → {functie}", "cod"),
                                           ("Metode cerute", metode, "mic")):
                p.addWidget(text_label(eticheta, "etichetaCamp"))
                if rol == "cod":  # capsulă cât textul
                    p.addWidget(text_label(valoare, rol), 0, Qt.AlignmentFlag.AlignLeft)
                else:
                    p.addWidget(text_label(valoare, rol, wrap=True))
            contract = W.QHBoxLayout()
            contract.setSpacing(6)
            contract.addWidget(imagine_icoana("bifa" if valid else "alerta", ACCENT if valid else "#b42318", 16))
            contract.addWidget(text_label("Respectă contractul" if valid else "NU respectă contractul: verifică "
                                          "numele metodelor", "camp"))
            contract.addStretch()
            p.addLayout(contract)
            p.addStretch()
            grila.addWidget(panel, 0, i)
        panel, p = card((20, 18, 20, 18), 10)
        p.addLayout(self._antet_modul("Modul 4", "Interfață grafică & API", "ecran"))
        stare = W.QHBoxLayout()
        stare.setSpacing(8)
        stare.addWidget(Pastila("Activ", ACCENT_VIU, punct=True))
        stare.addWidget(Pastila(f"versiunea {__version__}", "#007aff"))
        stare.addStretch()
        p.addLayout(stare)
        p.addWidget(text_label(
            "PyQt6 · Open-Meteo (vreme curentă și factor de penalizare transmis modulului 2) · "
            "hartă Folium / WebEngine, cu hartă offline din străzile OSM · export fișă HTML/PDF.", "mic", wrap=True))
        grila.addWidget(panel, 1, 0, 1, 3)
        layout.addLayout(grila)
        layout.addStretch()

    def _antet_modul(self, numar, titlu, simbol):
        row = W.QHBoxLayout()
        row.setSpacing(12)
        bula = W.QLabel()
        bula.setObjectName("bulaKpi")
        bula.setFixedSize(38, 38)
        bula.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bula.setPixmap(icoana(simbol, ACCENT, 19).pixmap(QtCore.QSize(19, 19), 2.0))
        row.addWidget(bula)
        col = W.QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(text_label(numar.upper(), "eticheta"))
        col.addWidget(text_label(titlu, "titluCard"))
        row.addLayout(col, 1)
        return row

    # ================================================================ date

    def _ruleaza(self, functie, *args, gata=None, eroare=None):
        lucrator = Lucrator(functie, *args)
        lucrator.setAutoDelete(False)
        self._lucratori.add(lucrator)

        def final(rezultat, callback):
            self._lucratori.discard(lucrator)
            if callback:
                callback(rezultat)

        lucrator.semnale.gata.connect(lambda r: final(r, gata))
        lucrator.semnale.eroare.connect(lambda e: final(e, eroare or self._eroare_generica))
        QtCore.QThreadPool.globalInstance().start(lucrator)

    def _eroare_generica(self, exc):
        self._ocupat(False)
        self.status.showMessage(f"Eroare: {exc}", 10000)
        W.QMessageBox.warning(self, "Eroare", f"{type(exc).__name__}: {exc}")

    def _ocupat(self, ocupat: bool, mesaj: str = "", buton: ButonAnimat | None = None):
        for b in (self.btn_planifica, self.btn_grupeaza, self.btn_ruta):
            b.seteaza_incarcare(ocupat and b is buton)
        are_comenzi = not ocupat and self.plan is not None and bool(self.plan.comenzi)
        for b in (self.btn_planifica, self.btn_grupeaza, self.btn_export):
            b.setEnabled(are_comenzi)
        self.btn_ruta.setEnabled(are_comenzi and bool(self.plan.zone))
        self._stralucire.setEnabled(self.btn_planifica.isEnabled() or self.btn_planifica._incarca)
        self.selector.setEnabled(not ocupat and bool(self.depozite))
        if ocupat:
            W.QApplication.setOverrideCursor(Qt.CursorShape.BusyCursor)
            self.status.showMessage(mesaj)
        elif W.QApplication.overrideCursor():
            W.QApplication.restoreOverrideCursor()

    def _incarca_depozite(self):
        try:
            self.depozite = self.sursa.depozite()
        except Exception as exc:
            self.depozite = []
            W.QMessageBox.warning(self, "Modulul 1", f"Nu am putut încărca depozitele:\n{exc}")
        with QtCore.QSignalBlocker(self.selector):
            self.selector.clear()
            for d in self.depozite:
                self.selector.addItem(d.nume, d.id)
            self.selector.setPlaceholderText("Alege un depozit" if self.depozite else "Niciun depozit disponibil")
            self.selector.setCurrentIndex(-1)
        self._numar_comenzi = {}
        for d in self.depozite:
            try:
                self._numar_comenzi[d.id] = len(self.sursa.comenzi(d.id))
            except Exception:
                self._numar_comenzi[d.id] = None
        self._umple_depozite()
        self.harta_depozite.afiseaza(self.depozite, None)
        if self.depozite:
            self.selector.setCurrentIndex(0)
        else:
            self._schimba_depozit(-1)

    def _umple_depozite(self):
        _goleste(self.grila_depozite)
        self._tile_depozite = {}
        if not self.depozite:
            gol, g = card((24, 24, 24, 24))
            g.addWidget(text_label("Niciun depozit disponibil. Verifică modulul 1.", "descriere"))
            self.grila_depozite.addWidget(gol, 0, 0)
            return
        selectat = self.plan.depozit.id if self.plan else None
        for i, d in enumerate(self.depozite):
            tile, t = card((18, 16, 18, 14), 8, raza=20, interactiv=True)
            row = W.QHBoxLayout()
            row.setSpacing(10)
            bula = W.QLabel()
            bula.setObjectName("bulaKpi")
            bula.setFixedSize(38, 38)
            bula.setAlignment(Qt.AlignmentFlag.AlignCenter)
            bula.setPixmap(icoana("depozit", ACCENT, 19).pixmap(QtCore.QSize(19, 19), 2.0))
            row.addWidget(bula)
            col = W.QVBoxLayout()
            col.setSpacing(0)
            col.addWidget(text_label(d.nume, "numeTile"))
            col.addWidget(text_label(d.adresa or "Adresă necunoscută", "mic"))
            row.addLayout(col, 1)
            t.addLayout(row)
            t.addWidget(text_label(f"{d.lat:.5f}, {d.lon:.5f}", "cod"), 0, Qt.AlignmentFlag.AlignLeft)
            jos = W.QHBoxLayout()
            nr = self._numar_comenzi.get(d.id)
            jos.addWidget(Pastila("? comenzi" if nr is None else f"{nr} comenzi",
                                  ACCENT_VIU if nr else GRI))
            jos.addStretch()
            deschide = buton("Planifică aici", "sageata", "mic")
            deschide.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            deschide.clicked.connect(lambda _=False, id_d=d.id: self._deschide_depozit(id_d))
            jos.addWidget(deschide)
            t.addLayout(jos)
            tile.seteaza_nuanta(ACCENT_VIU if d.id == selectat else None)
            self._tile_depozite[d.id] = tile
            self.grila_depozite.addWidget(tile, i // 3, i % 3)
        for coloana in range(3):
            self.grila_depozite.setColumnStretch(coloana, 1)

    def _deschide_depozit(self, id_depozit):
        self.selector.setCurrentIndex(self.selector.findData(id_depozit))
        self.butoane_nav.button(0).click()

    def _schimba_depozit(self, index):
        depozit = self.depozite[index] if 0 <= index < len(self.depozite) else None
        self.zona_activa = None
        for id_d, tile in getattr(self, "_tile_depozite", {}).items():
            tile.seteaza_nuanta(ACCENT_VIU if depozit and id_d == depozit.id else None)
        if depozit is None:
            self.plan = None
            self._randeaza()
            return
        self._ocupat(True, "Se încarcă comenzile…")

        def gata(comenzi):
            self.plan = Planificare(depozit, comenzi, meteo=self.meteo_curenta)
            self._ocupat(False)
            self.status.showMessage(f"{depozit.nume}: {len(comenzi)} comenzi", 4000)
            self._randeaza()
            self._cere_meteo()

        self._ruleaza(self.sursa.comenzi, depozit.id, gata=gata)

    def _planifica(self, rute: bool, regrupeaza: bool):
        if not self.plan or not self.plan.comenzi:
            return
        plan = self.plan
        nr = self.nr_curieri.value()
        factor = self.meteo_curenta.factor_penalizare if self.meteo_curenta else 1.0
        refoloseste_zone = bool(plan.zone) and not regrupeaza

        def lucreaza():
            zone = plan.zone if refoloseste_zone else self.grupare.grupeaza(plan.comenzi, nr)
            dupa_id = {c.id: c for c in plan.comenzi}
            rezultat = {}
            if rute:
                for z in zone:
                    comenzi = [dupa_id[c] for c in z.id_comenzi if c in dupa_id]
                    rezultat[z.id] = self.rutare.calculeaza_ruta(plan.depozit, comenzi, z.id, factor)
            return zone, rezultat

        def gata(r):
            plan.zone, plan.rute = r
            plan.meteo = self.meteo_curenta
            self.zona_activa = None
            self._ocupat(False)
            mesaj = f"{len(plan.zone)} zone"
            if rute:
                mesaj += f" · {len(plan.rute)} rute · factor meteo ×{export.format_nr(factor, 2)}"
            self.status.showMessage(mesaj, 5000)
            self._randeaza()

        buton = self.btn_planifica if rute and regrupeaza else (self.btn_ruta if rute else self.btn_grupeaza)
        self._ocupat(True, "Se calculează rutele…" if rute else "Se grupează comenzile…", buton)
        self._ruleaza(lucreaza, gata=gata)

    def _cere_meteo(self):
        if self.plan:
            lat, lon = self.plan.depozit.lat, self.plan.depozit.lon
        else:
            lat, lon = config.CENTRU_HARTA

        def gata(m):
            self.meteo_curenta = m
            if self.plan:
                self.plan.meteo = m
            self._randeaza_meteo()

        def eroare(exc):
            self.meteo_curenta = None
            self._randeaza_meteo(str(exc))

        self._ruleaza(meteo.vreme_curenta, lat, lon, gata=gata, eroare=eroare)

    def _cauta_depozit(self):
        lat, lon = self.cauta_lat.value(), self.cauta_lon.value()
        try:
            d = self.sursa.depozit_cel_mai_apropiat(lat, lon)
        except Exception as exc:
            self.rezultat_cautare.setText("Eroare în modulul 1")
            self.detaliu_cautare.setText(str(exc))
            return
        if not d:
            self.rezultat_cautare.setText("Niciun depozit găsit")
            self.detaliu_cautare.setText("")
            return
        self.rezultat_cautare.setText(d.nume)
        self.detaliu_cautare.setText(f"la {export.format_distanta(_distanta_m((lat, lon), (d.lat, d.lon)))} "
                                     "în linie dreaptă · selectat ca depozit curent")
        self.selector.setCurrentIndex(self.selector.findData(d.id))

    def _exporta(self, fmt):
        if not self.plan:
            return
        nume = f"fisa_livrare_{self.plan.depozit.id}_{datetime.now():%Y%m%d_%H%M}.{fmt}"
        cale, _ = W.QFileDialog.getSaveFileName(self, "Salvează fișa de livrare", nume,
                                                "PDF (*.pdf)" if fmt == "pdf" else "HTML (*.html)")
        if not cale:
            return
        try:
            salvat = export.salveaza(self.plan, cale)
        except Exception as exc:
            W.QMessageBox.warning(self, "Export", f"Exportul a eșuat:\n{exc}")
            return
        self.status.showMessage(f"Fișa a fost salvată: {salvat.name}", 6000)
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(salvat)))

    def _selecteaza_zona(self, id_zona):
        self.zona_activa = None if self.zona_activa == id_zona else id_zona
        self._randeaza_ruta()
        self.harta.afiseaza(self.depozite, self.plan, self.zona_activa)
        for i in range(self.lista_zone.count()):
            w = self.lista_zone.itemAt(i).widget()
            if isinstance(w, ElementZona):
                w.seteaza_activ(w.id_zona == self.zona_activa)

    def _arata_zona(self, id_zona):
        self.butoane_nav.button(0).click()
        if self.zona_activa != id_zona:
            self._selecteaza_zona(id_zona)

    def _actualizeaza_stare_module(self):
        for cheie, impl in (("m1", self.sursa), ("m2", self.rutare), ("m3", self.grupare)):
            demo = servicii.este_demo(impl)
            self.pastile_module[cheie].seteaza("demo" if demo else "conectat", "#ff9500" if demo else ACCENT_VIU)
        self.pastile_module["m4"].seteaza("activ", ACCENT_VIU)

    # ============================================================ randare

    def _eta(self) -> dict[str, str]:
        """ETA estimat pentru fiecare comandă: fracțiunea din distanța rutei parcursă până la ea."""
        etas = {}
        if not self.plan:
            return etas
        start = datetime.now()
        for ruta in self.plan.rute.values():
            pct = list(ruta.puncte)
            cumul, total = [0.0], 0.0
            for a, b in zip(pct, pct[1:]):
                total += math.dist(a, b)
                cumul.append(total)
            dupa_id = {c.id: c for c in self.plan.comenzi}
            for cid in ruta.ordine_comenzi:
                c = dupa_id.get(cid)
                if not c or total == 0:
                    continue
                k = min(range(len(pct)), key=lambda i: math.dist(pct[i], (c.lat, c.lon)))
                etas[cid] = (start + timedelta(seconds=ruta.durata_s * cumul[k] / total)).strftime("%H:%M")
        return etas

    def _randeaza(self):
        plan = self.plan
        self.zona_activa = None
        self.harta.afiseaza(self.depozite, plan, None)
        self._ocupat(False)

        comenzi = plan.comenzi if plan else []
        self._etas = self._eta()
        self._culori = {z.id: culoare_zona(i) for i, z in enumerate(plan.zone)} if plan else {}
        self._ordine = {}
        if plan:
            for ruta in plan.rute.values():
                self._ordine.update({cid: i for i, cid in enumerate(ruta.ordine_comenzi, 1)})
        sortate = sorted(comenzi, key=lambda c: ((plan.zona_comenzii(c.id) or "~"), self._ordine.get(c.id, 0), c.id)) if plan else []

        if plan:
            adresa = f" · {plan.depozit.adresa}" if plan.depozit.adresa else ""
            self.subtitlu_harta.setText(f"{plan.depozit.nume}{adresa}")
        else:
            self.subtitlu_harta.setText("Alege un depozit din bara de sus.")

        mesaj = ("Alege un depozit din bara de sus." if not plan else "Acest depozit nu are comenzi alocate.")
        self.tabel_comenzi.umple([self._rand_comanda(c) for c in sortate], mesaj)
        self.rezumat_comenzi.setText(f"{len(comenzi)} · {plan.depozit.nume}" if plan else "")

        # pagina Comenzi: rânduri-titlu pe zone
        self._grupuri_comenzi = []
        if plan and plan.zone:
            for z in plan.zone:
                din_zona = [c for c in sortate if plan.zona_comenzii(c.id) == z.id]
                r = plan.rute.get(z.id)
                detaliu = f"{len(din_zona)} comenzi" + (f" · {export.format_km(r.distanta_m)} · "
                                                       f"{export.format_durata(r.durata_s)}" if r else "")
                self._grupuri_comenzi.append((RandGrup(f"Zona {z.id}", self._culori[z.id], detaliu), din_zona))
            fara = [c for c in sortate if not plan.zona_comenzii(c.id)]
            if fara:
                self._grupuri_comenzi.append((RandGrup("Fără zonă", GRI, f"{len(fara)} comenzi"), fara))
        else:
            self._grupuri_comenzi.append((None, sortate))
        self._mesaj_comenzi = mesaj
        self._umple_tabel_toate()

        # indicatori
        rute = list(plan.rute.values()) if plan else []
        self.ind_plan["comenzi"].seteaza(str(len(comenzi)) if plan else "—",
                                         f"{sum(c.stare == 'in_traseu' for c in comenzi)} deja în traseu" if plan else "")
        self.ind_plan["zone"].seteaza(str(len(plan.zone)) if plan and plan.zone else "—",
                                      "câte un curier pe zonă" if plan and plan.zone else "negrupate încă")
        self.ind_plan["dist"].seteaza(export.format_km(sum(r.distanta_m for r in rute)) if rute else "—",
                                      "toate rutele, dus-întors" if rute else "")
        self.ind_plan["timp"].seteaza(
            export.format_durata(max(r.durata_s for r in rute)) if rute else "—",
            f"timp total curieri: {export.format_durata(sum(r.durata_s for r in rute))}" if rute else "")

        # lista zonelor
        _goleste(self.lista_zone)
        if plan and plan.zone:
            self.detaliu_zone.setText("clic pentru a evidenția")
            for i, z in enumerate(plan.zone):
                r = plan.rute.get(z.id)
                detalii = f"{len(z.id_comenzi)} comenzi" + (
                    f" · {export.format_km(r.distanta_m)} · +{r.urcare_m:.0f} m" if r else " · fără rută")
                elem = ElementZona(z.id, culoare_zona(i), detalii, export.format_durata(r.durata_s) if r else "—")
                elem.apasat.connect(self._selecteaza_zona)
                self.lista_zone.addWidget(elem)
        else:
            self.detaliu_zone.setText("")
            self.lista_zone.addWidget(text_label("Apasă „Planifică” pentru a împărți comenzile pe curieri.", "mic",
                                                 wrap=True))

        self._umple_zone()
        self._randeaza_ruta()

    def _rand_comanda(self, c, extins=False):
        plan = self.plan
        zona = plan.zona_comenzii(c.id)
        text, culoare = STARI.get(c.stare, (c.stare, GRI))
        stare = Pastila(text, culoare)
        if extins:
            return [self._ordine.get(c.id, "—"), f"#{c.id}", c.destinatie, f"{c.lat:.5f}, {c.lon:.5f}",
                    self._etas.get(c.id, "—"), stare]
        return [f"#{c.id}", c.destinatie,
                Pastila(f"Zona {zona}", self._culori[zona], punct=True) if zona else "—",
                self._etas.get(c.id, "—"), stare]

    def _umple_tabel_toate(self):
        filtru = self.cautare.text().strip().lower()
        randuri = []
        for grup, comenzi in self._grupuri_comenzi:
            potrivite = [c for c in comenzi if not filtru or filtru in c.id.lower() or filtru in c.destinatie.lower()]
            if not potrivite:
                continue
            if grup:
                randuri.append(grup)
            randuri.extend(self._rand_comanda(c, extins=True) for c in potrivite)
        mesaj = f"Nicio comandă nu conține „{filtru}”." if filtru else getattr(self, "_mesaj_comenzi", "")
        self.tabel_toate.umple(randuri, mesaj)

    def _umple_zone(self):
        _goleste(self.grila_zone)
        plan = self.plan
        are_zone = bool(plan and plan.zone)
        self.zone_gol.setVisible(not are_zone)
        if not are_zone:
            return
        dupa_id = {c.id: c for c in plan.comenzi}
        for i, z in enumerate(plan.zone):
            culoare = culoare_zona(i)
            r = plan.rute.get(z.id)
            tile = Sticla(raza=22, opacitate=0.6, nuanta=culoare, interactiv=True)
            t = W.QVBoxLayout(tile)
            t.setContentsMargins(18, 16, 18, 16)
            t.setSpacing(10)
            sus = W.QHBoxLayout()
            punct = W.QLabel()
            punct.setFixedSize(12, 12)
            punct.setStyleSheet(f"background: {culoare}; border-radius: 6px;")
            sus.addWidget(punct)
            sus.addWidget(text_label(f"Zona {z.id}", "numeTile"))
            sus.addStretch()
            sus.addWidget(Pastila(export.format_durata(r.durata_s) if r else "fără rută", culoare if r else GRI))
            t.addLayout(sus)
            cifre = W.QHBoxLayout()
            cifre.setSpacing(14)
            for simbol, eticheta, valoare in (
                    ("colet", "Comenzi", str(len(z.id_comenzi))),
                    ("ruta", "Distanță", export.format_km(r.distanta_m) if r else "—"),
                    ("munte", "Urcare", f"+{r.urcare_m:.0f} m" if r else "—"),
                    ("panta", "Pantă", f"{export.format_nr(r.panta_medie_pct)}%" if r else "—")):
                cifre.addWidget(Indicator(simbol, eticheta, valoare, "valoareMica"))
            t.addLayout(cifre)
            profil = ProfilAltitudine(culoare, 54)
            profil.seteaza(r.profil_altitudine if r else (), culoare)
            t.addWidget(profil)
            lista = W.QVBoxLayout()
            lista.setSpacing(3)
            lista.addWidget(text_label("ORDINEA LIVRĂRII" if r else "COMENZI", "eticheta"))
            ordine = r.ordine_comenzi if r else z.id_comenzi
            for nr, cid in enumerate(ordine[:6], 1):
                c = dupa_id.get(cid)
                if c:
                    lista.addWidget(text_label(f"{nr}.  {c.destinatie}", "mic"))
            if len(ordine) > 6:
                lista.addWidget(text_label(f"și încă {len(ordine) - 6}", "mic"))
            t.addLayout(lista)
            t.addStretch()
            arata = buton("Arată pe hartă", "harta", "mic")
            arata.clicked.connect(lambda _=False, id_z=z.id: self._arata_zona(id_z))
            t.addWidget(arata, 0, Qt.AlignmentFlag.AlignLeft)
            self.grila_zone.addWidget(tile, i // 3, i % 3)
        for coloana in range(3):
            self.grila_zone.setColumnStretch(coloana, 1)

    def _randeaza_ruta(self):
        rute = list(self.plan.rute.values()) if self.plan else []
        culoare = ACCENT_VIU
        if self.zona_activa and self.plan and self.zona_activa in self.plan.rute:
            rute = [self.plan.rute[self.zona_activa]]
            idx = next(i for i, z in enumerate(self.plan.zone) if z.id == self.zona_activa)
            culoare = culoare_zona(idx)
            self.ruta_eticheta.seteaza(f"Zona {self.zona_activa}", culoare, punct=True)
            self.ind_eta.seteaza_eticheta("Durată")
            self.card_ruta.seteaza_nuanta(culoare)
        else:
            self.ruta_eticheta.seteaza("toate zonele" if rute else "negenerată", ACCENT_VIU if rute else GRI)
            self.ind_eta.seteaza_eticheta("Cel mai lung traseu")
            self.card_ruta.seteaza_nuanta(None)
        if not rute:
            for ind in (self.ind_eta, self.ind_dist, self.ind_urcare, self.ind_panta):
                ind.seteaza("—")
            self.profil.seteaza(())
            return
        dist = sum(r.distanta_m for r in rute)
        urcare = sum(r.urcare_m for r in rute)
        self.ind_eta.seteaza(export.format_durata(max(r.durata_s for r in rute)))
        self.ind_dist.seteaza(export.format_km(dist))
        self.ind_urcare.seteaza(f"+{urcare:.0f} m")
        self.ind_panta.seteaza(f"{export.format_nr(100 * urcare / dist)}%" if dist else "—")
        self.profil.seteaza([v for r in rute for v in r.profil_altitudine], culoare)

    def _randeaza_meteo(self, eroare: str | None = None):
        m = self.meteo_curenta
        if m is None:
            self.meteo_temp.setText("—°")
            self.meteo_desc.setText("API indisponibil")
            self.meteo_live.seteaza("offline", "#ff3b30", punct=True)
            self.meteo_live.setToolTip(eroare or "")
            self.pastila_meteo_sus.seteaza("Vreme indisponibilă", "alerta", "#b42318")
            self._nota_meteo("Fără date meteo: rutele se calculează fără penalizare (×1,00).", avertisment=True)
            for v in self.meteo_detalii.values():
                v.setText("—")
            return
        _, tip = meteo.categorie(m.cod_vreme)
        simbol = {"senin": "soare", "partial": "soare", "ploaie": "ploaie", "ninsoare": "zapada", "furtuna": "ploaie"}.get(tip, "vreme")
        culoare = {"soare": "#ff9500", "ploaie": "#007aff", "zapada": "#32ade6"}.get(simbol, "#8e8e93")
        self.meteo_icoana.setPixmap(icoana(simbol, culoare, 40).pixmap(QtCore.QSize(40, 40), 2.0))
        self.card_meteo.seteaza_nuanta({"senin": "#ff9f0a", "partial": "#ffcc00", "ploaie": "#0a84ff",
                                        "ninsoare": "#64d2ff", "furtuna": "#5e5ce6"}.get(tip))
        self.meteo_temp.setText(f"{m.temperatura_c:.0f}°")
        self.meteo_desc.setText(m.descriere)
        self.meteo_detalii["vant"].setText(f"{m.vant_kmh:.0f} km/h")
        self.meteo_detalii["umid"].setText(f"{m.umiditate_pct:.0f}%")
        self.meteo_detalii["prec"].setText(f"{export.format_nr(m.precipitatii_mm)} mm")
        self.meteo_live.seteaza(f"live {datetime.now():%H:%M}", ACCENT_VIU, punct=True)
        self.meteo_live.setToolTip("")
        self.pastila_meteo_sus.seteaza(f"{m.temperatura_c:.0f}° · {m.descriere}", simbol, culoare)
        if m.factor_penalizare > 1:
            motive = ", ".join(meteo.motive_penalizare(m))
            self._nota_meteo(f"Timp pe traseu +{(m.factor_penalizare - 1) * 100:.0f}% "
                             f"(×{export.format_nr(m.factor_penalizare, 2)}): {motive}.", avertisment=True)
        else:
            self._nota_meteo("Vreme bună pentru bicicletă: fără penalizare pe traseu.")

    def _nota_meteo(self, text: str, avertisment: bool = False):
        self.meteo_penalizare.setText(text)
        self.meteo_penalizare.setProperty("ton", "avertisment" if avertisment else "")
        self.meteo_penalizare.style().unpolish(self.meteo_penalizare)
        self.meteo_penalizare.style().polish(self.meteo_penalizare)
