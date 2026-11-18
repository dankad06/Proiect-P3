from .componente import ASSETS, HartaSchematica, Tabel, card, icoana, text_label, titlu_card
from .date import SursaDate
from .qt import QtCore, QtGui, QtWidgets as W


PAGINI = [
    ("Hartă și rute", "harta", "Planificare livrări", "Alege un depozit pentru a vedea comenzile alocate și ruta de livrare."),
    ("Comenzi", "colet", "Comenzi alocate", "Consultă comenzile pentru depozitul selectat."),
    ("Depozite", "depozit", "Depozite", "Punctele de plecare disponibile pentru livrări."),
    ("Zone de livrare", "zone", "Zone de livrare", "Grupurile de comenzi furnizate de modulul de analiză spațială."),
]


class FereastraDispecerat(W.QMainWindow):
    def __init__(self, sursa=None):
        super().__init__()
        self.sursa = sursa if sursa is not None else SursaDate()
        self.setWindowTitle("EcoRoute Dispatcher · EcoSpeed Courier")
        self.setWindowIcon(QtGui.QIcon(str(ASSETS / "emblema.svg")))
        self.resize(1240, 800)
        self.setMinimumSize(880, 580)
        self.setStyleSheet((ASSETS / "stil.qss").read_text(encoding="utf-8"))

        root = W.QWidget()
        self.setCentralWidget(root)
        shell = W.QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        shell.addWidget(self._navigatie())
        main = W.QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        shell.addLayout(main, 1)

        header = W.QFrame()
        header.setObjectName("baraSus")
        header.setFixedHeight(60)
        bar = W.QHBoxLayout(header)
        bar.setContentsMargins(26, 0, 26, 0)
        bar.addWidget(text_label("EcoRoute Dispatcher", "produs"))
        bar.addStretch()
        bar.addWidget(text_label("Prototip local", "badge"), 0, QtCore.Qt.AlignmentFlag.AlignVCenter)
        main.addWidget(header)

        self.pagini = W.QStackedWidget()
        main.addWidget(self.pagini, 1)
        self.selectoare = []
        self.tabele_comenzi = []
        for index, builder in enumerate((self._planificare, self._comenzi, self._depozite, self._zone)):
            scroll = W.QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(W.QFrame.Shape.NoFrame)
            page = W.QWidget()
            page.setObjectName("pagina")
            layout = W.QVBoxLayout(page)
            layout.setContentsMargins(24, 22, 24, 22)
            layout.setSpacing(14)
            layout.addWidget(text_label(PAGINI[index][2], "titluPagina"))
            descriere = text_label(PAGINI[index][3], "descriere")
            descriere.setWordWrap(True)
            layout.addWidget(descriere)
            builder(layout)
            scroll.setWidget(page)
            self.pagini.addWidget(scroll)
        self.butoane.idClicked.connect(self.pagini.setCurrentIndex)
        self.butoane.button(0).setChecked(True)
        self._incarca_depozite()

    def _navigatie(self):
        side = W.QFrame()
        side.setFixedWidth(202)
        side.setObjectName("lateral")
        nav = W.QVBoxLayout(side)
        nav.setContentsMargins(14, 18, 14, 18)
        nav.setSpacing(6)
        brand = W.QHBoxLayout()
        brand.setSpacing(9)
        logo = W.QLabel()
        logo.setFixedSize(44, 42)
        logo.setObjectName("logo")
        logo.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(self.windowIcon().pixmap(QtCore.QSize(38, 30), 2.0))
        brand.addWidget(logo)
        nume = W.QVBoxLayout()
        nume.setSpacing(0)
        nume.addWidget(text_label("EcoSpeed", "marca"))
        nume.addWidget(text_label("COURIER S.R.L.", "firma"))
        brand.addLayout(nume)
        brand.addStretch()
        nav.addLayout(brand)
        nav.addSpacing(31)
        nav.addWidget(text_label("DISPECERAT", "sectiuneNav"))
        nav.addSpacing(3)
        self.butoane = W.QButtonGroup(self)
        for index, (titlu, simbol, _, _) in enumerate(PAGINI):
            buton = W.QPushButton(titlu)
            buton.setObjectName("nav")
            buton.setCheckable(True)
            buton.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
            icon = icoana(simbol, "#c7dbce")
            activ = icoana(simbol, "#224c35")
            icon.addPixmap(activ.pixmap(QtCore.QSize(20, 20), 2.0),
                           QtGui.QIcon.Mode.Normal, QtGui.QIcon.State.On)
            buton.setIcon(icon)
            buton.setIconSize(QtCore.QSize(20, 20))
            self.butoane.addButton(buton, index)
            nav.addWidget(buton)
        nav.addStretch()
        linie = W.QFrame()
        linie.setObjectName("linieNav")
        linie.setFixedHeight(1)
        nav.addWidget(linie)
        nav.addSpacing(8)
        nav.addWidget(text_label("Modul 4", "modul"))
        nav.addWidget(text_label("Interfață grafică & API", "detaliuModul"))
        return side

    def _selector(self):
        selector = W.QComboBox()
        selector.setAccessibleName("Depozit")
        selector.setPlaceholderText("Alege un depozit")
        selector.setSizePolicy(W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Fixed)
        selector.currentIndexChanged.connect(self._schimba_depozit)
        self.selectoare.append(selector)
        return selector

    def _planificare(self, layout):
        row = W.QHBoxLayout()
        row.setSpacing(14)
        harta, h = card()
        titlu = titlu_card("Harta livrărilor", "harta")
        titlu.addWidget(text_label("Schematică", "eticheta"))
        h.addLayout(titlu)
        h.addWidget(HartaSchematica(), 1)
        indicatori = W.QHBoxLayout()
        for i, (nume, valoare) in enumerate((("Distanță", "— km"), ("Durată", "— min"), ("Urcare", "— m"))):
            if i:
                linie = W.QFrame()
                linie.setObjectName("separator")
                linie.setFixedWidth(1)
                indicatori.addWidget(linie)
                indicatori.addSpacing(7)
            stat = W.QVBoxLayout()
            stat.setSpacing(2)
            stat.addWidget(text_label(nume, "mic"))
            stat.addWidget(text_label(valoare, "valoare"))
            indicatori.addLayout(stat, 1)
        h.addLayout(indicatori)
        row.addWidget(harta, 2)

        dreapta = W.QVBoxLayout()
        dreapta.setSpacing(14)
        plan, p = card()
        plan.setMinimumWidth(216)
        p.addLayout(titlu_card("Planificare", "ruta"))
        p.addWidget(text_label("Depozit de plecare", "camp"))
        p.addWidget(self._selector())
        genereaza = W.QPushButton("Generează ruta")
        genereaza.setIcon(icoana("ruta"))
        genereaza.setEnabled(False)
        genereaza.setToolTip("Disponibil după conectarea modulului de rutare.")
        p.addWidget(genereaza)
        dreapta.addWidget(plan)
        vreme, v = card()
        vreme.setObjectName("meteo")
        v.addLayout(titlu_card("Vreme", "vreme"))
        v.addWidget(text_label("— °C", "temperatura"))
        detalii = W.QHBoxLayout()
        detalii.setSpacing(12)
        for nume, valoare in (("Vânt", "— km/h"), ("Precipitații", "— mm")):
            detaliu = W.QVBoxLayout()
            detaliu.setSpacing(2)
            detaliu.addWidget(text_label(nume, "mic"))
            detaliu.addWidget(text_label(valoare, "camp"))
            detalii.addLayout(detaliu, 1)
        v.addLayout(detalii)
        v.addWidget(text_label("Open-Meteo · în așteptare", "mic"))
        dreapta.addWidget(vreme)
        row.addLayout(dreapta, 1)
        layout.addLayout(row, 3)
        layout.addWidget(self._card_comenzi(export=True), 1)

    def _card_comenzi(self, export=False):
        panel, p = card()
        titlu = titlu_card("Comenzi alocate" if export else "Lista comenzilor", "colet")
        if export:
            btn = W.QPushButton("Exportă fișa")
            btn.setIcon(icoana("export", marime=16))
            btn.setEnabled(False)
            btn.setToolTip("Fișa va fi disponibilă după generarea rutei.")
            titlu.addWidget(btn)
        p.addLayout(titlu)
        tabel = Tabel(["ID comandă", "Destinație", "Zonă"], "Alege un depozit pentru a vedea comenzile.")
        self.tabele_comenzi.append(tabel)
        p.addWidget(tabel, 1)
        return panel

    def _comenzi(self, layout):
        row = W.QHBoxLayout()
        row.addWidget(text_label("Depozit de plecare", "camp"))
        selector = self._selector()
        selector.setFixedWidth(230)
        row.addWidget(selector)
        row.addStretch()
        layout.addLayout(row)
        layout.addWidget(self._card_comenzi(), 1)

    def _depozite(self, layout):
        panel, p = card()
        p.addLayout(titlu_card("Lista depozitelor", "depozit"))
        self.tabel_depozite = Tabel(["ID depozit", "Denumire"], "Niciun depozit disponibil.")
        p.addWidget(self.tabel_depozite, 1)
        layout.addWidget(panel, 1)

    def _zone(self, layout):
        panel, p = card()
        p.addLayout(titlu_card("Grupare comenzi", "zone"))
        p.addWidget(Tabel(["Zonă", "Comenzi"], "Zonele vor apărea după conectarea modulului de grupare."), 1)
        layout.addWidget(panel, 1)

    def _incarca_depozite(self):
        depozite = self.sursa.depozite()
        self.tabel_depozite.actualizeaza([(d.id, d.nume) for d in depozite], "Niciun depozit disponibil.")
        for selector in self.selectoare:
            with QtCore.QSignalBlocker(selector):
                selector.clear()
                for depozit in depozite:
                    selector.addItem(depozit.nume, depozit.id)
                selector.setPlaceholderText("Alege un depozit" if depozite else "Niciun depozit disponibil")
                selector.setCurrentIndex(-1)
                selector.setEnabled(bool(depozite))
        self._schimba_depozit(-1)

    def _schimba_depozit(self, index):
        for selector in self.selectoare:
            with QtCore.QSignalBlocker(selector):
                selector.setCurrentIndex(index)
        id_depozit = self.selectoare[0].currentData()
        comenzi = [] if id_depozit is None else self.sursa.comenzi_pentru(id_depozit)
        randuri = [(c.id, c.destinatie, c.zona or "—") for c in comenzi]
        mesaj = ("Alege un depozit pentru a vedea comenzile." if id_depozit is None
                 else "Acest depozit nu are comenzi alocate.")
        if self.selectoare[0].count() == 0:
            mesaj = "Comenzile vor apărea după încărcarea depozitelor."
        for tabel in self.tabele_comenzi:
            tabel.actualizeaza(randuri, mesaj)
