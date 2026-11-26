"""Fereastra principală EcoRoute Dispatcher.

Fereastra nu știe nimic despre PostGIS, NetworkX sau K-Means: primește cele trei
implementări din `servicii.py` și le apelează prin metodele din `contracte.py`.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

from . import config, export, meteo, servicii
from .componente import (ASSETS, ElementZona, Indicator, Lucrator, Pastila, ProfilAltitudine, Tabel, buton, card,
                         icoana, imagine_icoana, separator, text_label, titlu_card)
from .contracte import Grupare, Planificare, Rutare, SursaDate
from .harta import creeaza_harta, culoare_zona
from .qt import QtCore, QtGui, QtWidgets as W

Qt = QtCore.Qt

PAGINI = [
    ("Hartă && Rute", "harta"),
    ("Comenzi", "colet"),
    ("Depozite", "depozit"),
    ("Zone de livrare", "zone"),
    ("Module echipă", "puzzle"),
]
STARI = {
    "neplanificata": ("Planificată", "#7b8a80"),
    "alocata": ("Alocată", "#2f9e44"),
    "in_traseu": ("În traseu", "#2563eb"),
    "livrata": ("Livrată", "#0f766e"),
}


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
        self._lucratori: set[Lucrator] = set()

        self.setWindowTitle("EcoRoute Dispatcher · EcoSpeed Courier")
        self.setWindowIcon(QtGui.QIcon(str(ASSETS / "emblema.svg")))
        self.resize(1440, 900)
        self.setMinimumSize(1120, 720)
        self.setStyleSheet((ASSETS / "stil.qss").read_text(encoding="utf-8"))

        radacina = W.QWidget()
        radacina.setObjectName("radacina")
        self.setCentralWidget(radacina)
        exterior = W.QVBoxLayout(radacina)
        exterior.setContentsMargins(16, 14, 16, 10)
        exterior.setSpacing(14)
        exterior.addWidget(self._bara_sus())

        corp = W.QHBoxLayout()
        corp.setSpacing(16)
        corp.addWidget(self._navigatie())
        self.pagini = W.QStackedWidget()
        for constructor in (self._pagina_harta, self._pagina_comenzi, self._pagina_depozite,
                            self._pagina_zone, self._pagina_module):
            self.pagini.addWidget(self._pagina(constructor))
        corp.addWidget(self.pagini, 1)
        exterior.addLayout(corp, 1)

        self.status = W.QStatusBar()
        self.setStatusBar(self.status)

        self.butoane_nav.idClicked.connect(self.pagini.setCurrentIndex)
        self.butoane_nav.button(0).setChecked(True)

        self.timer_meteo = QtCore.QTimer(self, interval=10 * 60 * 1000, timeout=self._cere_meteo)
        self.timer_meteo.start()
        self._incarca_depozite()
        self._cere_meteo()

    # ================================================================ structura

    def _bara_sus(self):
        bara, l = card("baraSus", (18, 10, 18, 10))
        row = W.QHBoxLayout()
        row.setSpacing(14)
        logo = W.QLabel()
        logo.setPixmap(self.windowIcon().pixmap(QtCore.QSize(54, 30), 2.0))
        row.addWidget(logo)
        row.addWidget(text_label("EcoRoute Dispatcher", "produs"))
        row.addWidget(separator(vertical=True))
        row.addWidget(text_label("Planificare și optimizare rute pentru curieri pe bicicletă", "subtitlu"))
        row.addWidget(imagine_icoana("frunza", "#3fae4a", 18))
        row.addStretch()
        self.pastila_meteo_sus = Pastila("Vreme: se încarcă…", "#2f9e44", punct=True)
        row.addWidget(self.pastila_meteo_sus)
        utilizator = buton("Dispecer", "grup", "utilizator")
        utilizator.setEnabled(False)
        row.addWidget(utilizator)
        l.addLayout(row)
        bara.setFixedHeight(64)
        return bara

    def _navigatie(self):
        lateral, nav = card("lateral", (12, 16, 12, 16), 6)
        lateral.setFixedWidth(214)
        self.butoane_nav = W.QButtonGroup(self)
        for index, (titlu, simbol) in enumerate(PAGINI):
            b = W.QPushButton(titlu)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            icon = icoana(simbol, "#2c5e3b")
            icon.addPixmap(icoana(simbol, "#ffffff").pixmap(QtCore.QSize(20, 20), 2.0),
                           QtGui.QIcon.Mode.Normal, QtGui.QIcon.State.On)
            b.setIcon(icon)
            b.setIconSize(QtCore.QSize(20, 20))
            self.butoane_nav.addButton(b, index)
            nav.addWidget(b)

        nav.addSpacing(14)
        nav.addWidget(text_label("STARE MODULE", "sectiuneNav"))
        self.pastile_module = {}
        for cheie, nume in (("m1", "1 · Baze de date"), ("m2", "2 · Grafuri"), ("m3", "3 · Clustering"),
                            ("m4", "4 · Interfață & API")):
            row = W.QHBoxLayout()
            row.setContentsMargins(8, 0, 4, 0)
            row.addWidget(text_label(nume, "mic"))
            row.addStretch()
            pastila = Pastila()
            self.pastile_module[cheie] = pastila
            row.addWidget(pastila)
            nav.addLayout(row)
        self._actualizeaza_stare_module()

        nav.addStretch()
        ilustratie = W.QLabel()
        ilustratie.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ilustratie.setPixmap(icoana("bicicleta", "#3fae4a", 96, 1.3).pixmap(QtCore.QSize(96, 96), 2.0))
        nav.addWidget(ilustratie)
        slogan = text_label("Livrări urbane\nmai verzi", "slogan")
        slogan.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav.addWidget(slogan)
        return lateral

    def _pagina(self, constructor):
        scroll = W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(W.QFrame.Shape.NoFrame)
        pagina = W.QWidget()
        pagina.setObjectName("pagina")
        layout = W.QVBoxLayout(pagina)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(14)
        constructor(layout)
        scroll.setWidget(pagina)
        return scroll

    # ============================================================ pagina hartă

    def _pagina_harta(self, layout):
        # bara de acțiuni
        actiuni = W.QHBoxLayout()
        actiuni.setSpacing(10)
        self.btn_planifica = buton("Planifică", "magie", "principal", "#ffffff")
        self.btn_planifica.setToolTip("Grupează comenzile în zone și calculează câte o rută pentru fiecare.")
        self.btn_planifica.clicked.connect(lambda: self._planifica(rute=True, regrupeaza=True))
        self.btn_grupeaza = buton("Grupează zone", "grup", "actiune")
        self.btn_grupeaza.setToolTip("Modulul 3: împarte comenzile depozitului pe curieri.")
        self.btn_grupeaza.clicked.connect(lambda: self._planifica(rute=False, regrupeaza=True))
        self.btn_ruta = buton("Optimizează traseu", "ruta", "actiune")
        self.btn_ruta.setToolTip("Modulul 2: A* cu cost distanță + pantă + factor meteo.")
        self.btn_ruta.clicked.connect(lambda: self._planifica(rute=True, regrupeaza=False))
        self.btn_export = buton("Export", "export", "actiune")
        meniu = W.QMenu(self.btn_export)
        meniu.addAction("Fișă de livrare HTML…", lambda: self._exporta("html"))
        meniu.addAction("Fișă de livrare PDF…", lambda: self._exporta("pdf"))
        self.btn_export.setMenu(meniu)
        for b in (self.btn_planifica, self.btn_grupeaza, self.btn_ruta, self.btn_export):
            actiuni.addWidget(b)
        actiuni.addStretch()
        actiuni.addWidget(text_label("Curieri", "camp"))
        self.nr_curieri = W.QSpinBox()
        self.nr_curieri.setRange(1, len(config.CULORI_ZONE))
        self.nr_curieri.setValue(config.NR_CURIERI)
        self.nr_curieri.setToolTip("Numărul de zone (curieri) în care se grupează comenzile.")
        actiuni.addWidget(self.nr_curieri)
        layout.addLayout(actiuni)

        # stânga: hartă deasupra, planificare + comenzi dedesubt; dreapta: vreme, rută, zone
        corp = W.QHBoxLayout()
        corp.setSpacing(14)
        stanga = W.QVBoxLayout()
        stanga.setSpacing(14)
        corp.addLayout(stanga, 1)

        harta_card, h = card("card", (10, 10, 10, 10), 8, umbra=False)
        self.harta = creeaza_harta()
        h.addWidget(self.harta, 1)
        h.addLayout(self._legenda())
        stanga.addWidget(harta_card, 5)

        dreapta = W.QVBoxLayout()
        dreapta.setSpacing(14)
        dreapta.setContentsMargins(0, 0, 0, 0)
        dreapta.addWidget(self._card_meteo())
        dreapta.addWidget(self._card_ruta())
        dreapta.addWidget(self._card_zone(), 1)
        col = W.QWidget()
        col.setFixedWidth(360)
        col.setLayout(dreapta)
        corp.addWidget(col)
        layout.addLayout(corp, 1)

        jos = W.QHBoxLayout()
        jos.setSpacing(14)
        jos.addWidget(self._card_planificare())
        comenzi_card, c = card()
        self.titlu_comenzi = text_label("", "detaliuCard")
        titlu = titlu_card("Comenzi alocate", "colet")
        titlu.insertWidget(2, self.titlu_comenzi)
        self.rezumat_comenzi = text_label("", "mic")
        titlu.addWidget(self.rezumat_comenzi)
        c.addLayout(titlu)
        self.tabel_comenzi = Tabel(["ID comandă", "Destinație", "Zonă", "ETA", "Stare"],
                                   "Alege un depozit pentru a vedea comenzile.", extinsa=1)
        self.tabel_comenzi.setMinimumHeight(170)
        c.addWidget(self.tabel_comenzi, 1)
        jos.addWidget(comenzi_card, 1)
        stanga.addLayout(jos, 3)

    def _legenda(self):
        row = W.QHBoxLayout()
        row.setContentsMargins(8, 0, 8, 2)
        row.setSpacing(16)
        for text, simbol in (("Depozit", "depozit"), ("Comandă", "colet"), ("Rută / zonă", "ruta")):
            row.addWidget(imagine_icoana(simbol, "#2f9e44", 15))
            row.addWidget(text_label(text, "mic"))
        row.addStretch()
        tip = ("Hartă interactivă · OpenStreetMap" if getattr(self.harta, "ESTE_INTERACTIVA", False)
               else "Hartă offline · instalează PyQt6-WebEngine și folium pentru harta interactivă")
        row.addWidget(text_label(tip, "mic"))
        return row

    def _card_meteo(self):
        panel, p = card()
        titlu = titlu_card("Stare vreme", "vreme", "(acum)")
        self.meteo_live = Pastila("—", "#7b8a80", punct=True)
        titlu.addWidget(self.meteo_live)
        p.addLayout(titlu)
        row = W.QHBoxLayout()
        row.setSpacing(14)
        self.meteo_icoana = imagine_icoana("vreme", "#e8a317", 46)
        row.addWidget(self.meteo_icoana)
        col = W.QVBoxLayout()
        col.setSpacing(0)
        self.meteo_temp = text_label("— °C", "temperatura")
        self.meteo_desc = text_label("Se încarcă…", "mic")
        col.addWidget(self.meteo_temp)
        col.addWidget(self.meteo_desc)
        row.addLayout(col)
        row.addWidget(separator(vertical=True))
        detalii = W.QGridLayout()
        detalii.setHorizontalSpacing(8)
        detalii.setVerticalSpacing(4)
        self.meteo_detalii = {}
        for i, (cheie, simbol, nume) in enumerate((("vant", "vant", "Vânt"), ("umid", "picatura", "Umiditate"),
                                                    ("prec", "ploaie", "Precipitații"))):
            detalii.addWidget(imagine_icoana(simbol, "#2f9e44", 15), i, 0)
            detalii.addWidget(text_label(nume, "mic"), i, 1)
            valoare = text_label("—", "camp")
            valoare.setAlignment(Qt.AlignmentFlag.AlignRight)
            self.meteo_detalii[cheie] = valoare
            detalii.addWidget(valoare, i, 2)
        row.addLayout(detalii, 1)
        p.addLayout(row)
        self.meteo_penalizare = text_label("Penalizare traseu: —", "notaVerde", wrap=True)
        p.addWidget(self.meteo_penalizare)
        return panel

    def _card_ruta(self):
        panel, p = card()
        titlu = titlu_card("Rută recomandată", "ruta")
        self.ruta_eticheta = Pastila("toate zonele", "#2f9e44")
        titlu.addWidget(self.ruta_eticheta)
        p.addLayout(titlu)
        grila = W.QGridLayout()
        grila.setHorizontalSpacing(12)
        grila.setVerticalSpacing(10)
        self.ind_eta = Indicator("ceas", "Durată")
        self.ind_dist = Indicator("ruta", "Distanță")
        self.ind_urcare = Indicator("munte", "Urcare")
        self.ind_panta = Indicator("munte", "Pantă medie")
        grila.addWidget(self.ind_eta, 0, 0)
        grila.addWidget(self.ind_dist, 0, 1)
        grila.addWidget(self.ind_urcare, 1, 0)
        grila.addWidget(self.ind_panta, 1, 1)
        p.addLayout(grila)
        self.profil = ProfilAltitudine()
        p.addWidget(self.profil)
        return panel

    def _card_zone(self):
        panel, p = card()
        p.addLayout(titlu_card("Comenzi grupate", "zone", "(zone)"))
        self.lista_zone = W.QVBoxLayout()
        self.lista_zone.setSpacing(6)
        p.addLayout(self.lista_zone)
        p.addStretch()
        return panel

    def _card_planificare(self):
        panel, p = card()
        panel.setFixedWidth(300)
        p.addLayout(titlu_card("Planificare livrări", "ceas"))
        p.addWidget(text_label("Alege depozitul", "camp"))
        self.selector = W.QComboBox()
        self.selector.setAccessibleName("Depozit")
        self.selector.currentIndexChanged.connect(self._schimba_depozit)
        p.addWidget(self.selector)
        p.addWidget(separator())
        grila = W.QGridLayout()
        grila.setHorizontalSpacing(12)
        grila.setVerticalSpacing(12)
        self.ind_plan = {}
        for i, (cheie, simbol, nume) in enumerate((("comenzi", "colet", "Comenzi"), ("zone", "grup", "Zone"),
                                                   ("dist", "ruta", "Distanță totală"), ("timp", "ceas", "Timp total"))):
            ind = Indicator(simbol, nume)
            self.ind_plan[cheie] = ind
            grila.addWidget(ind, i // 2, i % 2)
        p.addLayout(grila)
        p.addStretch()
        return panel

    # ========================================================== celelalte pagini

    def _antet_pagina(self, layout, titlu, descriere):
        layout.addWidget(text_label(titlu, "titluPagina"))
        layout.addWidget(text_label(descriere, "descriere", wrap=True))

    def _pagina_comenzi(self, layout):
        self._antet_pagina(layout, "Comenzi", "Toate comenzile depozitului selectat, în ordinea livrării dacă ruta a fost generată.")
        panel, p = card()
        p.addLayout(titlu_card("Lista comenzilor", "colet"))
        self.tabel_toate = Tabel(["#", "ID comandă", "Destinație", "Coordonate", "Zonă", "ETA", "Stare"],
                                 "Alege un depozit pe pagina „Hartă & Rute”.", extinsa=2)
        p.addWidget(self.tabel_toate, 1)
        layout.addWidget(panel, 1)

    def _pagina_depozite(self, layout):
        self._antet_pagina(layout, "Depozite", "Punctele de plecare din baza de date (modulul 1).")
        panel, p = card()
        p.addLayout(titlu_card("Lista depozitelor", "depozit"))
        self.tabel_depozite = Tabel(["ID", "Denumire", "Adresă", "Coordonate", "Comenzi"], "Niciun depozit disponibil.",
                                     extinsa=2)
        self.tabel_depozite.setMinimumHeight(220)
        p.addWidget(self.tabel_depozite)
        layout.addWidget(panel)

        cauta, c = card()
        c.addLayout(titlu_card("Cel mai apropiat depozit", "tinta", "(interogare de proximitate PostGIS)"))
        row = W.QHBoxLayout()
        row.setSpacing(10)
        self.cauta_lat = W.QDoubleSpinBox(decimals=5, minimum=-90, maximum=90, value=config.CENTRU_HARTA[0])
        self.cauta_lon = W.QDoubleSpinBox(decimals=5, minimum=-180, maximum=180, value=config.CENTRU_HARTA[1])
        for nume, camp in (("Lat", self.cauta_lat), ("Lon", self.cauta_lon)):
            row.addWidget(text_label(nume, "camp"))
            camp.setFixedWidth(130)
            row.addWidget(camp)
        b = buton("Caută", "tinta", "actiune")
        b.clicked.connect(self._cauta_depozit)
        row.addWidget(b)
        self.rezultat_cautare = text_label("", "camp")
        row.addWidget(self.rezultat_cautare, 1)
        c.addLayout(row)
        layout.addWidget(cauta)
        layout.addStretch()

    def _pagina_zone(self, layout):
        self._antet_pagina(layout, "Zone de livrare", "Grupurile de comenzi produse de modulul 3 și rutele calculate de modulul 2.")
        panel, p = card()
        p.addLayout(titlu_card("Zone și rute", "zone"))
        self.tabel_zone = Tabel(["Zonă", "Comenzi", "Distanță", "Durată", "Urcare", "Pantă medie"],
                                "Apasă „Grupează zone” sau „Planifică” pe pagina „Hartă & Rute”.")
        p.addWidget(self.tabel_zone, 1)
        layout.addWidget(panel, 1)

    def _pagina_module(self, layout):
        self._antet_pagina(layout, "Module echipă", "Ce implementare folosește acum interfața pentru fiecare modul. "
                           "Legătura se face într-un singur loc: interfata/servicii.py (vezi interfata/README.md).")
        grila = W.QGridLayout()
        grila.setSpacing(14)
        info = [
            ("Modul 1 · Baze de date spațiale", "baza_date/", self.sursa, SursaDate, "sursa_date()",
             "depozite() · comenzi(id_depozit) · depozit_cel_mai_apropiat(lat, lon)"),
            ("Modul 2 · Analiză pe grafuri", "grafuri/", self.rutare, Rutare, "rutare()",
             "calculeaza_ruta(depozit, comenzi, id_zona, factor_meteo) → Ruta"),
            ("Modul 3 · Spatial Data Science", "ml/", self.grupare, Grupare, "grupare()",
             "grupeaza(comenzi, nr_curieri) → list[Zona]"),
        ]
        for i, (titlu, folder, impl, protocol, functie, metode) in enumerate(info):
            panel, p = card()
            p.addLayout(titlu_card(titlu, "puzzle"))
            demo = servicii.este_demo(impl)
            valid = isinstance(impl, protocol)
            p.addWidget(Pastila("Placeholder demo" if demo else "Conectat", "#e08a1e" if demo else "#2f9e44", punct=True),
                        0, Qt.AlignmentFlag.AlignLeft)
            for eticheta, valoare in (("Folder", folder), ("Clasă folosită", type(impl).__name__),
                                      ("Se schimbă în", f"servicii.py → {functie}"), ("Metode cerute", metode),
                                      ("Respectă contractul", "da" if valid else "NU · verifică numele metodelor")):
                p.addWidget(text_label(eticheta, "mic"))
                p.addWidget(text_label(valoare, "camp", wrap=True))
            p.addStretch()
            grila.addWidget(panel, 0, i)
        panel, p = card()
        p.addLayout(titlu_card("Modul 4 · Interfață grafică & API", "puzzle"))
        p.addWidget(Pastila("Activ", "#2f9e44", punct=True), 0, Qt.AlignmentFlag.AlignLeft)
        p.addWidget(text_label(
            "PyQt6 · Open-Meteo (vreme curentă + factor de penalizare transmis modulului 2) · "
            "Folium/WebEngine pentru hartă · export fișă HTML/PDF.", "camp", wrap=True))
        grila.addWidget(panel, 1, 0, 1, 3)
        layout.addLayout(grila)
        layout.addStretch()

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

    def _ocupat(self, ocupat: bool, mesaj: str = ""):
        for b in (self.btn_planifica, self.btn_grupeaza, self.btn_ruta):
            b.setEnabled(not ocupat and self.plan is not None and bool(self.plan.comenzi))
        self.btn_export.setEnabled(not ocupat and self.plan is not None and bool(self.plan.comenzi))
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
                self.selector.addItem(icoana("depozit", "#2f9e44", 16), d.nume, d.id)
            self.selector.setPlaceholderText("Alege un depozit" if self.depozite else "Niciun depozit disponibil")
            self.selector.setCurrentIndex(-1)
        randuri = []
        for d in self.depozite:
            try:
                nr = len(self.sursa.comenzi(d.id))
            except Exception:
                nr = "?"
            randuri.append([d.id, d.nume, d.adresa or "—", f"{d.lat:.5f}, {d.lon:.5f}", nr])
        self.tabel_depozite.umple(randuri)
        if self.depozite:
            self.selector.setCurrentIndex(0)
        else:
            self._schimba_depozit(-1)

    def _schimba_depozit(self, index):
        depozit = self.depozite[index] if 0 <= index < len(self.depozite) else None
        self.zona_activa = None
        if depozit is None:
            self.plan = None
            self._randeaza()
            return
        self._ocupat(True, "Se încarcă comenzile…")

        def gata(comenzi):
            self.plan = Planificare(depozit, comenzi, meteo=self.meteo_curenta)
            self._ocupat(False)
            self.status.showMessage(f"{depozit.nume}: {len(comenzi)} comenzi", 5000)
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
            self.status.showMessage(
                f"{len(plan.zone)} zone" + (f", {len(plan.rute)} rute (factor meteo ×{factor:.2f})" if rute else ""), 6000)
            self._randeaza()

        self._ocupat(True, "Se calculează rutele…" if rute else "Se grupează comenzile…")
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
        try:
            d = self.sursa.depozit_cel_mai_apropiat(self.cauta_lat.value(), self.cauta_lon.value())
        except Exception as exc:
            self.rezultat_cautare.setText(f"Eroare modul 1: {exc}")
            return
        self.rezultat_cautare.setText(f"→ {d.nume} ({d.id})" if d else "Niciun depozit găsit.")
        if d:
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
        self.status.showMessage(f"Fișa a fost salvată: {salvat}", 8000)
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(salvat)))

    def _selecteaza_zona(self, id_zona):
        self.zona_activa = None if self.zona_activa == id_zona else id_zona
        self._randeaza_ruta()
        for i in range(self.lista_zone.count()):
            w = self.lista_zone.itemAt(i).widget()
            if isinstance(w, ElementZona):
                w.seteaza_activ(w.id_zona == self.zona_activa)

    def _actualizeaza_stare_module(self):
        for cheie, impl in (("m1", self.sursa), ("m2", self.rutare), ("m3", self.grupare)):
            demo = servicii.este_demo(impl)
            self.pastile_module[cheie].seteaza("demo" if demo else "conectat", "#e08a1e" if demo else "#2f9e44")
        self.pastile_module["m4"].seteaza("activ", "#2f9e44")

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
        self.harta.afiseaza(self.depozite, plan)
        self._ocupat(False)

        comenzi = plan.comenzi if plan else []
        etas = self._eta()
        culori = {z.id: culoare_zona(i) for i, z in enumerate(plan.zone)} if plan else {}
        ordine = {}
        if plan:
            for ruta in plan.rute.values():
                ordine.update({cid: i for i, cid in enumerate(ruta.ordine_comenzi, 1)})
        sortate = sorted(comenzi, key=lambda c: ((plan.zona_comenzii(c.id) or "~"), ordine.get(c.id, 0), c.id)) if plan else []

        def rand(c, extins=False):
            zona = plan.zona_comenzii(c.id)
            text, culoare = STARI.get(c.stare, (c.stare, "#7b8a80"))
            celule = [f"#{c.id}", c.destinatie]
            if extins:
                celule = [ordine.get(c.id, "—")] + celule + [f"{c.lat:.5f}, {c.lon:.5f}"]
            return celule + [Pastila(f"Zona {zona}", culori[zona], punct=True) if zona else "—",
                             etas.get(c.id, "—"), Pastila(text, culoare)]

        mesaj = ("Alege un depozit pentru a vedea comenzile." if not plan
                 else "Acest depozit nu are comenzi alocate.")
        self.tabel_comenzi.umple([rand(c) for c in sortate], mesaj)
        self.tabel_toate.umple([rand(c, True) for c in sortate], mesaj)
        self.titlu_comenzi.setText(f"({plan.depozit.nume})" if plan else "")
        self.rezumat_comenzi.setText(f"{len(comenzi)} comenzi · {len(plan.zone)} zone" if plan else "")

        # planificare
        rute = plan.rute.values() if plan else []
        self.ind_plan["comenzi"].seteaza(str(len(comenzi)) if plan else "—")
        self.ind_plan["zone"].seteaza(f"{len(plan.zone)} zone" if plan and plan.zone else "—")
        self.ind_plan["dist"].seteaza(export.format_km(sum(r.distanta_m for r in rute)) if rute else "—")
        self.ind_plan["timp"].seteaza(export.format_durata(sum(r.durata_s for r in rute)) if rute else "—")

        # lista zonelor
        while self.lista_zone.count():
            w = self.lista_zone.takeAt(0).widget()
            if w:
                w.deleteLater()
        if plan and plan.zone:
            for i, z in enumerate(plan.zone):
                r = plan.rute.get(z.id)
                detalii = f"{len(z.id_comenzi)} comenzi" + (
                    f" · {export.format_km(r.distanta_m)} · +{r.urcare_m:.0f} m" if r else "")
                elem = ElementZona(z.id, culoare_zona(i), detalii, export.format_durata(r.durata_s) if r else "fără rută")
                elem.apasat.connect(self._selecteaza_zona)
                self.lista_zone.addWidget(elem)
        else:
            gol = text_label("Apasă „Planifică” pentru a grupa comenzile pe curieri.", "mic", wrap=True)
            self.lista_zone.addWidget(gol)

        self.tabel_zone.umple([
            [Pastila(f"Zona {z.id}", culoare_zona(i), punct=True), len(z.id_comenzi)] + (
                [export.format_km(r.distanta_m), export.format_durata(r.durata_s), f"+{r.urcare_m:.0f} m",
                 f"{r.panta_medie_pct:.1f}%"] if (r := plan.rute.get(z.id)) else ["—"] * 4)
            for i, z in enumerate(plan.zone if plan else [])])
        self._randeaza_ruta()

    def _randeaza_ruta(self):
        rute = list(self.plan.rute.values()) if self.plan else []
        if self.zona_activa and self.plan and self.zona_activa in self.plan.rute:
            rute = [self.plan.rute[self.zona_activa]]
            idx = next(i for i, z in enumerate(self.plan.zone) if z.id == self.zona_activa)
            self.ruta_eticheta.seteaza(f"Zona {self.zona_activa}", culoare_zona(idx), punct=True)
        else:
            self.ruta_eticheta.seteaza("toate zonele" if rute else "negenerată", "#2f9e44" if rute else "#7b8a80")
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
        self.ind_panta.seteaza(f"{100 * urcare / dist:.1f}%".replace(".", ",") if dist else "—")
        self.profil.seteaza([v for r in rute for v in r.profil_altitudine])

    def _randeaza_meteo(self, eroare: str | None = None):
        m = self.meteo_curenta
        if m is None:
            self.meteo_temp.setText("— °C")
            self.meteo_desc.setText("API indisponibil")
            self.meteo_live.seteaza("offline", "#c2410c", punct=True)
            self.meteo_live.setToolTip(eroare or "")
            self.pastila_meteo_sus.seteaza("Vreme indisponibilă", "#c2410c", punct=True)
            self.meteo_penalizare.setText("Fără date meteo: rutele se calculează fără penalizare (×1,00).")
            for v in self.meteo_detalii.values():
                v.setText("—")
            return
        _, tip = meteo.categorie(m.cod_vreme)
        simbol = {"senin": "soare", "partial": "soare", "ploaie": "ploaie", "ninsoare": "zapada", "furtuna": "ploaie"}.get(tip, "vreme")
        culoare = {"soare": "#e8a317", "ploaie": "#2563eb", "zapada": "#0ea5e9"}.get(simbol, "#64748b")
        self.meteo_icoana.setPixmap(icoana(simbol, culoare, 46).pixmap(QtCore.QSize(46, 46), 2.0))
        self.meteo_temp.setText(f"{m.temperatura_c:.0f} °C")
        self.meteo_desc.setText(m.descriere)
        self.meteo_detalii["vant"].setText(f"{m.vant_kmh:.0f} km/h")
        self.meteo_detalii["umid"].setText(f"{m.umiditate_pct:.0f}%")
        self.meteo_detalii["prec"].setText(f"{m.precipitatii_mm:.1f} mm")
        self.meteo_live.seteaza(f"live {datetime.now():%H:%M}", "#2f9e44", punct=True)
        self.pastila_meteo_sus.seteaza(f"{m.descriere} · {m.temperatura_c:.0f} °C", "#2f9e44", punct=True)
        if m.factor_penalizare > 1:
            self.meteo_penalizare.setText(
                f"Penalizare traseu ×{m.factor_penalizare:.2f}: timpii de livrare cresc cu "
                f"{(m.factor_penalizare - 1) * 100:.0f}%.")
        else:
            self.meteo_penalizare.setText("Vreme bună pentru bicicletă: fără penalizare pe traseu.")
