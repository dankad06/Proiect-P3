"""Fereastra EcoRoute Dispatcher: ține starea și leagă panourile de modulele echipei.

Fereastra nu știe nimic despre PostGIS, NetworkX sau K-Means: primește cele trei implementări din
`servicii.py` și le apelează prin metodele din `contracte.py`. Panourile (`ui/panouri.py`) doar arată
starea și anunță ce s-a apăsat; tot ce se schimbă trece prin `_actualizeaza`.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from . import config, export, meteo, servicii
from .contracte import Depozit, Grupare, Meteo, Planificare, Rutare, SursaDate
from .orar import Orar, distanta_m
from .qt import QtCore, QtGui, QtWidgets as W
from .ui import harta_web, tema
from .ui.controale import RandMeniu, UrmaresteIntrarea
from .ui.cronologie import Cronologie
from .ui.harta import Harta, StareHarta
from .ui.lucru import ruleaza
from .ui.panouri import (LATIME, Antet, ControaleHarta, Mesaj, Navigare, PanouComenzi, PanouDepozite, PanouPlan,
                         Vremea, adauga, goleste)
from .ui.sticla import Foaie, Scena
from .ui.tema import Greutate

Qt = QtCore.Qt
PLAN, COMENZI, DEPOZITE = range(3)
MARGINE, SUS, INALT_SUS = 16, 84, 52
JOS = 24                  # sub panouri rămâne o fâșie pentru scară și „© OpenStreetMap”


class FereastraDispecerat(W.QMainWindow):
    def __init__(self, sursa: SursaDate | None = None, rutare: Rutare | None = None, grupare: Grupare | None = None):
        super().__init__()
        self.sursa, self.rutare, self.grupare = sursa, rutare, grupare

        # ---- starea aplicației
        self.depozite: list[Depozit] = []
        self.numar_comenzi: dict[str, int | None] = {}
        self.plan: Planificare | None = None
        self.orare: dict[str, Orar] = {}
        self.plecare = datetime.now()
        self.confirmat: datetime | None = None
        self.meteo: Meteo | None = None
        self.factor_folosit = 1.0
        self.meteo_folosita = True             # planul de acum ține cont de vreme?
        self.pagina = PLAN
        self.zona: str | None = None
        self.oprire: str | None = None
        self.secunda: float | None = None      # momentul ales cu mouse-ul în cronologie
        self.punct: tuple[float, float] | None = None
        self.apropiat: Depozit | None = None
        self._intrare = UrmaresteIntrarea(self)
        self._calcul = 0                       # numărul ultimului calcul cerut; rezultatele mai vechi se ignoră
        self._asteapta_module = False

        self.setWindowTitle("EcoRoute Dispatcher")
        self.setWindowIcon(QtGui.QIcon(str(config.ASSETS / "emblema.svg")))
        self._construieste()
        self._leaga()
        self._potriveste_pe_ecran()

        self._ceas = QtCore.QTimer(self, interval=5000, timeout=self._bate_ceasul)
        self._ceas.start()
        self._timer_meteo = QtCore.QTimer(self, interval=10 * 60 * 1000, timeout=self._cere_meteo)
        self._timer_meteo.start()
        self._replanifica = QtCore.QTimer(self, singleShot=True, interval=350, timeout=self.planifica)
        self._actualizeaza()
        self._incarca_module()
        self._cere_meteo()

    # ================================================================ construcție

    def _construieste(self):
        self.scena = Scena()
        self.setCentralWidget(self.scena)
        self.harta = Harta(self.scena)
        self.harta.lower()
        self.web: harta_web.HartaWeb | None = None       # se creează abia când e cerută (Chromium pornește greu)
        self.antet = Antet(self.scena, self.windowIcon())
        self.navigare = Navigare(self.scena, ["Plan", "Comenzi", "Depozite"])
        self.vremea = Vremea(self.scena)
        self.panou_plan = PanouPlan(self.scena)
        self.panou_depozite = PanouDepozite(self.scena)
        self.panou_comenzi = PanouComenzi(self.scena)
        self.cronologie = Cronologie(self.scena)
        self.controale = ControaleHarta(self.scena, harta_web.disponibila())
        self.mesaj = Mesaj(self.scena)
        self.foaie_depozite = Foaie(self.scena, LATIME)
        self.foaie_export = Foaie(self.scena, 320)
        self.foaie_vreme = Foaie(self.scena, 330)
        self.foaie_module = Foaie(self.scena, 400)
        for w in (self.panou_depozite, self.panou_comenzi, self.cronologie):
            w.hide()

    def _leaga(self):
        self.navigare.comutator.schimbat.connect(self._schimba_pagina)
        self.antet.module.clicked.connect(self._arata_module)
        self.vremea.apasata.connect(self._arata_vremea)

        p = self.panou_plan
        p.cere_depozite.connect(self._arata_depozite)
        p.curieri_schimbati.connect(self._curieri_schimbati)
        p.actiune.connect(self._actiune)
        p.zona_aleasa.connect(self.alege_zona)
        p.oprire_sub_mouse.connect(self._evidentiaza_oprirea)

        d = self.panou_depozite
        d.depozit_ales.connect(self.alege_depozit)
        d.planifica_aici.connect(lambda: self.navigare.comutator.alege(PLAN))
        d.punct_scris.connect(self._cauta_depozit)
        d.inaltime_schimbata.connect(self._aranjeaza)
        self.panou_comenzi.comanda_aleasa.connect(self._arata_comanda)

        self.cronologie.secunda_aleasa.connect(self._alege_secunda)
        self.cronologie.oprire_sub_mouse.connect(self._evidentiaza_oprirea)
        self.cronologie.zona_apasata.connect(self.alege_zona)

        self.harta.zona_apasata.connect(self.alege_zona)
        self.harta.oprire_sub_mouse.connect(lambda c: self._evidentiaza_oprirea(c, deruleaza=True))
        self.harta.punct_ales.connect(self._cauta_depozit)
        self.harta.depozit_apasat.connect(self.alege_depozit)

        b = self.controale.butoane
        b["plus"].clicked.connect(lambda: self.strat.mareste(1.6))
        b["minus"].clicked.connect(lambda: self.strat.mareste(1 / 1.6))
        b["incadreaza"].clicked.connect(lambda: self.strat.incadreaza())
        if "straturi" in b:
            b["straturi"].clicked.connect(self._schimba_stratul)

        def scurtatura(taste, functie):
            QtGui.QShortcut(QtGui.QKeySequence(taste), self, activated=functie)
        for i in range(3):
            scurtatura(f"Ctrl+{i + 1}", lambda i=i: self.navigare.comutator.alege(i))
        scurtatura("Ctrl++", lambda: self.strat.mareste(1.6))
        scurtatura("Ctrl+-", lambda: self.strat.mareste(1 / 1.6))
        scurtatura("Ctrl+0", lambda: self.strat.incadreaza())
        scurtatura("Ctrl+F", self._cauta_comenzi)
        scurtatura("Esc", lambda: self.alege_zona(None))
        scurtatura("F11", self._comuta_ecran_complet)
        scurtatura("Ctrl+Q", self.close)
        if "straturi" in b:
            scurtatura("Ctrl+M", self._schimba_stratul)

    @property
    def strat(self):
        """Harta care se vede acum."""
        return self.web if self.web is not None and self.web.isVisibleTo(self.scena) else self.harta

    # ================================================================ fereastra

    def _potriveste_pe_ecran(self):
        """Fereastra încape în spațiul liber al ecranului, cu tot cu bara de titlu Windows."""
        ecran = (self.screen() or W.QApplication.primaryScreen()).availableGeometry()
        latime, inaltime = min(1440, ecran.width() - 48), min(900, ecran.height() - 80)
        self.setMinimumSize(min(1040, latime), min(640, inaltime))
        self.resize(latime, inaltime)
        self.move(ecran.x() + (ecran.width() - latime) // 2, ecran.y() + max(0, (ecran.height() - inaltime - 32) // 2))
        self.ecran_mic = ecran.width() < 1280 or ecran.height() < 780
        self._era_maximizata = False

    def afiseaza(self):
        """Pe ecrane mici pornește maximizată, altfel ca fereastră normală, centrată."""
        self.showMaximized() if self.ecran_mic else self.show()

    def _comuta_ecran_complet(self):
        if self.isFullScreen():
            self.showMaximized() if self._era_maximizata else self.showNormal()
        else:
            self._era_maximizata = self.isMaximized()
            self.showFullScreen()

    def showEvent(self, event):
        super().showEvent(event)
        tema.coloreaza_bara_titlu(self)
        self.windowHandle().installEventFilter(self._intrare)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "mesaj"):
            self._aranjeaza()
            self.strat.incadreaza(False)

    def _aranjeaza(self):
        """Pune panourile la locul lor. Totul plutește peste hartă, deci pozițiile se calculează aici."""
        w, h, m = self.scena.width(), self.scena.height(), MARGINE
        for strat in (self.harta, self.web):
            if strat is not None:
                strat.setGeometry(0, 0, w, h)
        self.antet.setGeometry(m, m, LATIME, INALT_SUS)
        nav = self.navigare.comutator.width() + 8
        self.navigare.setGeometry(max(LATIME + 2 * m, (w - nav) // 2), m, nav, INALT_SUS)
        vreme = self.vremea.latime()
        self.vremea.setGeometry(w - m - vreme, m, vreme, INALT_SUS)

        loc = h - SUS - JOS
        for panou in (self.panou_plan, self.panou_depozite):
            panou.setGeometry(m, SUS, LATIME, min(loc, panou.inaltime_dorita()))
        lat = min(w - 2 * m, 1080)
        self.panou_comenzi.setGeometry((w - lat) // 2, SUS, lat, loc)
        x, inalt = LATIME + 2 * m, self.cronologie.inaltime()
        self.cronologie.setGeometry(x, h - JOS - inalt, w - x - m, inalt)
        self.controale.adjustSize()
        self.controale.move(w - m - self.controale.width(), SUS)

        jos = inalt + JOS + m if self.pagina == PLAN and self.orare else JOS
        margini = QtCore.QMargins(x, SUS - m, self.controale.width() + m, jos)
        for strat in (self.harta, self.web):
            if strat is not None:
                strat.margini = margini
        self.mesaj.centru, self.mesaj.sus = x + (w - x) // 2, SUS
        self.mesaj.aseaza()

    # ================================================================ starea → ecran

    def _stare_harta(self) -> StareHarta:
        return StareHarta(depozite=self.depozite, plan=self.plan, orare=self.orare, zona=self.zona, oprire=self.oprire,
                          secunda=self._secunda_aratata(), mod_depozite=self.pagina == DEPOZITE, punct=self.punct,
                          apropiat=self.apropiat)

    def _secunda_aratata(self) -> float | None:
        """Momentul ales cu mouse-ul sau, după confirmare, momentul de acum (poziția estimată a curierilor)."""
        if self.secunda is not None:
            return self.secunda
        if self.confirmat and self.orare:
            trecut = (datetime.now() - self.plecare).total_seconds()
            if trecut < max(o.durata_s for o in self.orare.values()):
                return trecut
        return None

    def _actualizeaza(self, plan_nou: bool = False, incadreaza: bool = False):
        nota = ""
        if self.plan and self.plan.rute and not self.meteo_folosita:
            nota = "Nu am putut afla vremea, așa că orele sunt calculate pentru vreme bună."
        self.panou_plan.arata(self.plan, self.orare, self.plecare, self.zona, self.confirmat, nota, bool(self.depozite))
        self.panou_comenzi.arata(self.plan, self.orare, self.plecare)
        self.panou_depozite.arata(self.depozite, self.numar_comenzi, self.plan.depozit.id if self.plan else None)
        self.cronologie.arata(self.orare, self.plecare, plan_nou and bool(self.orare))
        self.panou_plan.setVisible(self.pagina == PLAN)
        self.panou_depozite.setVisible(self.pagina == DEPOZITE)
        self.panou_comenzi.setVisible(self.pagina == COMENZI)
        self.controale.setVisible(self.pagina != COMENZI)
        self.cronologie.setVisible(self.pagina == PLAN and bool(self.orare))
        self._aranjeaza()
        self._actualizeaza_evidentierea(plan_nou)
        if incadreaza:
            self.strat.incadreaza()

    def _actualizeaza_evidentierea(self, plan_nou: bool = False):
        """Partea care se schimbă la fiecare mișcare de mouse: ieftină, fără reconstruit panouri."""
        self.strat.arata(self._stare_harta(), plan_nou)
        self.cronologie.evidentiaza(self.zona, self.oprire, self._secunda_aratata())
        self.panou_plan.evidentiaza(self.oprire)

    def _bate_ceasul(self):
        """Până la confirmare, plecarea e „acum”, deci orele se mută odată cu ceasul. După, curierii înaintează."""
        if not self.orare or self.secunda is not None:
            return
        acum = datetime.now()
        if self.confirmat:
            self._actualizeaza_evidentierea()
        elif acum.strftime("%H:%M") != self.plecare.strftime("%H:%M"):
            self.plecare = acum
            self._actualizeaza()

    # ================================================================ acțiunile dispecerului

    def _schimba_pagina(self, pagina: int):
        self.pagina, self.oprire, self.secunda = pagina, None, None
        self.mesaj.hide()
        self._actualizeaza(incadreaza=pagina != COMENZI)

    def alege_zona(self, id_zona: str | None):
        if self.pagina != PLAN or not self.plan or id_zona == self.zona:
            id_zona = None           # al doilea clic pe aceeași zonă o deselectează
        if id_zona == self.zona:
            return
        self.zona = id_zona
        self._actualizeaza(incadreaza=True)

    def _evidentiaza_oprirea(self, id_comanda: str | None, deruleaza: bool = False):
        if id_comanda != self.oprire:
            self.oprire = id_comanda
            self._actualizeaza_evidentierea()
            self.panou_plan.evidentiaza(id_comanda, deruleaza)

    def _alege_secunda(self, secunda: float | None):
        if secunda != self.secunda:
            self.secunda = secunda
            self._actualizeaza_evidentierea()

    def _arata_comanda(self, id_comanda: str):
        self.navigare.comutator.alege(PLAN)
        zona = self.plan.zona_comenzii(id_comanda) if self.plan else None
        if zona != self.zona:
            self.alege_zona(zona)
        self._evidentiaza_oprirea(id_comanda, deruleaza=True)

    def _cauta_comenzi(self):
        self.navigare.comutator.alege(COMENZI)
        self.panou_comenzi.cautare.setFocus()

    def _curieri_schimbati(self, _numar: int):
        if self.plan and self.plan.zone:       # planul există deja: se reface singur, fără alt clic
            self._replanifica.start()

    def _actiune(self, nume: str):
        if self.panou_plan.principal.lucreaza:
            return
        {"planifica": self.planifica, "confirma": self.confirma, "exporta": self._arata_export}[nume]()

    def _schimba_stratul(self):
        if self.strat is self.web:
            self.web.hide()
            self.harta.show()
            self.harta.redeseneaza()
        else:
            if self.web is None:
                self.web = harta_web.HartaWeb(self.scena)
                self.web.zona_apasata.connect(self.alege_zona)
                self.web.punct_ales.connect(self._cauta_depozit)
            self.web.stackUnder(self.scena.umbre)
            self.web.show()
            self.windowHandle().installEventFilter(self._intrare)   # Chromium face Qt să recreeze fereastra
            self.harta.hide()
        self._aranjeaza()
        self._actualizeaza_evidentierea()
        self.strat.incadreaza(False)

    # ================================================================ modulele echipei

    def _incarca_module(self):
        """Conectarea la bază și construirea grafului durează; fereastra apare imediat și le așteaptă."""
        def sursa_gata(r):
            self.sursa, self.depozite, self.numar_comenzi = r
            self._stare_module()
            if self.depozite:
                self.alege_depozit(self.depozite[0].id)
            else:
                self._actualizeaza()
                self.mesaj.arata("Baza de date nu are niciun depozit.", eroare=True)

        def restul_gata(r):
            self.grupare, self.rutare = r
            self._stare_module()
            if self._asteapta_module:
                self._asteapta_module = False
                self.planifica()

        def citeste():
            sursa = self.sursa or servicii.sursa_date()
            depozite = sursa.depozite()
            numar = {}
            for d in depozite:
                try:
                    numar[d.id] = len(sursa.comenzi(d.id))
                except Exception:
                    numar[d.id] = None
            return sursa, depozite, numar

        ruleaza(citeste, gata=sursa_gata, eroare=lambda e: self._eroare("Nu am putut citi depozitele", e))
        ruleaza(lambda: (self.grupare or servicii.grupare(), self.rutare or servicii.rutare()), gata=restul_gata,
                eroare=lambda e: self._eroare("Modulele de grupare și rutare nu au pornit", e))

    def _eroare(self, ce: str, exc: Exception):
        self._ocupat(False)
        self._actualizeaza()
        self.mesaj.arata(f"{ce}: {exc}", eroare=True)

    def _ocupat(self, da: bool):
        self.panou_plan.principal.seteaza_lucreaza(da)

    def alege_depozit(self, id_depozit: str):
        depozit = next((d for d in self.depozite if d.id == id_depozit), None)
        if depozit is None:
            return
        self.foaie_depozite.inchide()
        if self.plan and self.plan.depozit.id == id_depozit:
            return
        self._calcul += 1
        nr = self._calcul
        self._asteapta_module = False
        self.mesaj.hide()
        self._ocupat(False)

        def gata(comenzi):
            if nr != self._calcul:
                return
            self.plan = Planificare(depozit, comenzi, meteo=self.meteo)
            self.orare, self.confirmat, self.zona, self.oprire, self.secunda = {}, None, None, None, None
            self._actualizeaza(plan_nou=True, incadreaza=self.pagina == PLAN)
            self._cere_meteo()

        ruleaza(self.sursa.comenzi, id_depozit, gata=gata, eroare=lambda e: self._eroare("Nu am putut citi comenzile", e))

    def planifica(self, pastreaza_zonele: bool = False):
        """Întâi grupează comenzile pe curieri (modulul 3), apoi calculează ruta fiecăruia (modulul 2)."""
        plan = self.plan
        if not plan or not plan.comenzi:
            return
        self.mesaj.hide()
        self._ocupat(True)
        self._actualizeaza()
        if self.grupare is None or self.rutare is None:
            self._asteapta_module = True       # pornește singur când modulele sunt gata
            return
        self._calcul += 1
        nr, curieri = self._calcul, self.panou_plan.curieri.valoare
        factor = self.meteo.factor_penalizare if self.meteo else 1.0
        avea_zone = bool(plan.zone)

        def rute():
            dupa_id = {c.id: c for c in plan.comenzi}
            rezultat = {}
            for z in plan.zone:
                comenzi = [dupa_id[c] for c in z.id_comenzi if c in dupa_id]
                rezultat[z.id] = self.rutare.calculeaza_ruta(plan.depozit, comenzi, z.id, factor)
            return rezultat, {k: Orar(r, dupa_id) for k, r in rezultat.items()}

        def rute_gata(r):
            if nr != self._calcul:
                return
            plan.rute, self.orare = r
            plan.meteo, self.factor_folosit, self.meteo_folosita = self.meteo, factor, self.meteo is not None
            self.plecare = datetime.now()
            self._ocupat(False)
            self._actualizeaza(plan_nou=True, incadreaza=True)

        def esuat(ce):
            return lambda e: self._eroare(ce, e) if nr == self._calcul else None

        def calculeaza_rute():
            if nr == self._calcul:             # între timp poate a fost ales alt depozit
                ruleaza(rute, gata=rute_gata, eroare=esuat("Rutele nu s-au putut calcula"))

        def zone_gata(zone):
            if nr != self._calcul:
                return
            plan.zone, plan.rute, self.orare = zone, {}, {}
            self.zona = self.oprire = self.confirmat = None
            self._actualizeaza(plan_nou=True)
            # la primul plan, zonele rămân o clipă singure pe hartă: se vede ce a făcut gruparea
            QtCore.QTimer.singleShot(0 if avea_zone else 900, calculeaza_rute)

        if pastreaza_zonele and plan.zone:
            zone_gata(plan.zone)
        else:
            ruleaza(self.grupare.grupeaza, plan.comenzi, curieri, gata=zone_gata,
                    eroare=esuat("Comenzile nu s-au putut grupa"))

    def confirma(self):
        """Comenzile din plan, încă neplanificate, devin „Alocate”, iar ora plecării rămâne fixă."""
        plan = self.plan
        if not plan or not plan.rute:
            return
        in_zone = {cid for z in plan.zone for cid in z.id_comenzi}
        # `Comanda` e imuabilă (frozen): facem copii cu starea nouă
        plan.comenzi = [replace(c, stare="alocata") if c.id in in_zone and c.stare == "neplanificata" else c
                        for c in plan.comenzi]
        self.confirmat = self.plecare = datetime.now()
        self._actualizeaza()

    # ================================================================ vremea

    def _cere_meteo(self):
        lat, lon = (self.plan.depozit.lat, self.plan.depozit.lon) if self.plan else config.CENTRU_HARTA
        ruleaza(meteo.vreme_curenta, lat, lon, gata=self._vreme_noua, eroare=lambda _e: self._vreme_noua(None))

    def _vreme_noua(self, m: Meteo | None):
        self.meteo, self.ora_meteo = m, datetime.now()
        if m is None:
            self.vremea.arata("", "Vreme indisponibilă", "orele nu țin cont de ea", True)
        else:
            plus = round((m.factor_penalizare - 1) * 100)
            self.vremea.arata(f"{m.temperatura_c:.0f}°", m.descriere,
                              f"+{plus}% timp pe traseu" if plus else "fără întârzieri", plus > 0)
            if self.orare and not self.confirmat and abs(m.factor_penalizare - self.factor_folosit) > 0.01:
                self.mesaj.arata("Vremea s-a schimbat de când ai făcut planul.", buton="Recalculează",
                                 la_buton=lambda: self.planifica(pastreaza_zonele=True))
        self._aranjeaza()

    # ================================================================ depozite

    def _cauta_depozit(self, lat: float, lon: float):
        self.punct = (lat, lon)
        self.panou_depozite.pune_punct(lat, lon)

        def gata(d: Depozit | None):
            if self.punct != (lat, lon):
                return
            self.apropiat = d
            if d is None:
                self.panou_depozite.raspunde("Baza de date nu are niciun depozit.", eroare=True)
            else:
                self.panou_depozite.raspunde(
                    f"{d.nume}, la {export.format_distanta(distanta_m((lat, lon), (d.lat, d.lon)))} în linie dreaptă.")
            self._actualizeaza()

        ruleaza(self.sursa.depozit_cel_mai_apropiat, lat, lon, gata=gata,
                eroare=lambda e: self.panou_depozite.raspunde(f"Căutarea a eșuat: {e}", eroare=True))

    # ================================================================ foile mici

    def _arata_depozite(self):
        f = self.foaie_depozite
        goleste(f.continut)
        for d in self.depozite:
            n = self.numar_comenzi.get(d.id)
            rand = RandMeniu(d.nume, "" if n is None else export.cu_numar(n, "comandă", "comenzi"),
                             ales=bool(self.plan and d.id == self.plan.depozit.id))
            rand.clicked.connect(lambda _=False, id_d=d.id: self.alege_depozit(id_d))
            adauga(f.continut, rand)
        f.deschide(self.panou_plan.titlu, x=MARGINE)

    def _arata_export(self):
        f = self.foaie_export
        if not self.plan:
            return
        goleste(f.continut)
        optiuni = [("Fișă PDF", "de tipărit, câte un tabel pentru fiecare curier", "pdf"),
                   ("Fișă HTML", "de trimis sau de deschis în browser", "html")]
        if harta_web.disponibila():
            optiuni.append(("Hartă interactivă", "rutele pe OpenStreetMap, ca pagină web", "harta"))
        for nume, sub, fel in optiuni:
            rand = RandMeniu(nume, sub=sub)
            rand.clicked.connect(lambda _=False, fel=fel: (f.inchide(), self._exporta(fel)))
            adauga(f.continut, rand)
        f.deschide(self.panou_plan.secundar if self.panou_plan.secundar.isVisible() else self.panou_plan.principal,
                   in_sus=True)

    def _exporta(self, fel: str):
        baza = "harta_rute" if fel == "harta" else "fisa_livrare"
        extensie = "pdf" if fel == "pdf" else "html"
        nume = f"{baza}_{self.plan.depozit.id}_{datetime.now():%Y%m%d_%H%M}.{extensie}"
        cale, _ = W.QFileDialog.getSaveFileName(self, "Salvează", nume, "PDF (*.pdf)" if fel == "pdf" else "HTML (*.html)")
        if not cale:
            return
        try:
            if fel == "harta":
                with open(cale, "w", encoding="utf-8") as fisier:
                    fisier.write(harta_web.genereaza_html(StareHarta(plan=self.plan, orare=self.orare), export=True))
            else:
                export.salveaza(self.plan, cale, self.plecare)
        except Exception as exc:
            self._eroare("Fișierul nu s-a putut salva", exc)
            return
        self.mesaj.arata("Salvat.", buton="Deschide",
                         la_buton=lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(cale)))

    def _randuri_foaie(self, foaie: Foaie, titlu: str, randuri: list[tuple[str, str, str]], nota: str = ""):
        """O foaie care doar informează: titlu, perechi (nume, valoare, explicație) și o notă."""
        c = foaie.continut
        goleste(c)
        adauga(c, tema.eticheta(titlu, 19, Greutate.DemiBold))
        for nume, valoare, explicatie in randuri:
            w = W.QWidget()
            g = W.QGridLayout(w)
            g.setContentsMargins(0, 8, 0, 0)
            g.setVerticalSpacing(1)
            g.addWidget(tema.eticheta(nume, 15, Greutate.DemiBold if explicatie else Greutate.Normal), 0, 0)
            g.addWidget(tema.eticheta(valoare, 15, Greutate.DemiBold), 0, 1, Qt.AlignmentFlag.AlignRight)
            g.setColumnStretch(0, 1)
            if explicatie:
                g.addWidget(tema.eticheta(explicatie, 13, culoare=tema.CERNEALA_2, pe_randuri=True), 1, 0, 1, 2)
            adauga(c, w)
        if nota:
            text = tema.eticheta(nota, 14, culoare=tema.CERNEALA_2, pe_randuri=True)
            text.setContentsMargins(0, 12, 0, 0)
            adauga(c, text)

    def _arata_vremea(self):
        m = self.meteo
        if m is None:
            randuri = []
            nota = "Open-Meteo nu răspunde. Se încearcă din nou la fiecare 10 minute."
        else:
            randuri = [("Vânt", f"{m.vant_kmh:.0f} km/h", ""), ("Umiditate", f"{m.umiditate_pct:.0f}%", ""),
                       ("Precipitații", f"{export.format_nr(m.precipitatii_mm)} mm", "")]
            motive = ", ".join(meteo.motive_penalizare(m))
            nota = (f"Pe traseu se merge mai încet: {motive}. Timpul crește cu {round((m.factor_penalizare - 1) * 100)}%."
                    if m.factor_penalizare > 1 else "Vreme bună de bicicletă, timpul pe traseu rămâne cel normal.")
            nota += f" Date de la Open-Meteo, ora {self.ora_meteo:%H:%M}."
        self.foaie_vreme.continut.setContentsMargins(22, 18, 22, 20)
        self._randuri_foaie(self.foaie_vreme, "Vremea", randuri, nota)
        self.foaie_vreme.deschide(self.vremea, la_dreapta=True)

    def _stare_module(self):
        demo = sum(servicii.este_demo(x) for x in (self.sursa, self.grupare, self.rutare) if x is not None)
        self.antet.module.setText(f"{export.cu_numar(demo, 'modul demo', 'module demo')}" if demo else "Module")

    def _arata_module(self):
        randuri = []
        for nume, impl, protocol, functie, ce in (
                ("Baza de date", self.sursa, SursaDate, "sursa_date()", "depozite, comenzi și căutarea de proximitate"),
                ("Rutare", self.rutare, Rutare, "rutare()", "A* pe străzi, cu pantă și vreme"),
                ("Grupare", self.grupare, Grupare, "grupare()", "împarte comenzile pe curieri")):
            if impl is None:
                randuri.append((nume, "se încarcă", ce))
                continue
            stare = ("nu respectă contractul" if not isinstance(impl, protocol)
                     else "date demo" if servicii.este_demo(impl) else "conectat")
            randuri.append((nume, stare, f"{ce}\n{type(impl).__name__}, din servicii.{functie}"))
        self.foaie_module.continut.setContentsMargins(22, 18, 22, 20)
        self._randuri_foaie(self.foaie_module, "Modulele echipei", randuri)
        self.foaie_module.deschide(self.antet.module, x=LATIME + 2 * MARGINE)   # lângă panou, nu peste el
