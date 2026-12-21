"""Operațiile lente (bază de date, A*, clustering, vreme) rulează pe alt fir, ca fereastra să nu înghețe."""

from __future__ import annotations

import traceback

from ..qt import QtCore, Signal


class _Semnale(QtCore.QObject):
    gata = Signal(object)
    eroare = Signal(object)


class Lucrator(QtCore.QRunnable):
    def __init__(self, functie, *args):
        super().__init__()
        self.setAutoDelete(False)
        self.functie, self.args = functie, args
        self.semnale = _Semnale()

    def run(self):
        try:
            rezultat = self.functie(*self.args)
        except Exception as exc:  # orice eroare a modulelor ajunge în interfață, nu închide aplicația
            self.semnale.eroare.emit(exc)
        else:
            self.semnale.gata.emit(rezultat)


def _scrie_eroarea(exc: Exception):
    traceback.print_exception(exc)


_in_lucru: set[Lucrator] = set()


def ruleaza(functie, *args, gata=None, eroare=None) -> Lucrator:
    """Rulează `functie(*args)` pe un fir separat; `gata(rezultat)` / `eroare(exc)` se apelează pe firul UI."""
    lucrator = Lucrator(functie, *args)
    _in_lucru.add(lucrator)     # fără referința asta, Python ar șterge obiectul înainte să termine

    def final(valoare, callback):
        _in_lucru.discard(lucrator)
        if callback:
            callback(valoare)

    lucrator.semnale.gata.connect(lambda r: final(r, gata))
    lucrator.semnale.eroare.connect(lambda e: final(e, eroare or _scrie_eroarea))
    QtCore.QThreadPool.globalInstance().start(lucrator)
    return lucrator
