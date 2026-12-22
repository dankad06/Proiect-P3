"""Datele fișei de livrare, aceleași pentru PDF și HTML: cine, unde, în ce ordine și la ce oră."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from . import config
from .contracte import Comanda, Planificare, Ruta
from .export import cu_numar, format_km
from .orar import Orar, ora


@dataclass(frozen=True)
class RandFisa:
    numar: int
    comanda: Comanda
    ora: str             # „” cât timp zona nu are rută


@dataclass(frozen=True)
class FisaCurier:
    zona: str
    culoare: str
    randuri: list[RandFisa]
    ruta: Ruta | None
    pleaca: str
    intoarce: str

    @property
    def rezumat(self) -> str:
        text = cu_numar(len(self.randuri), "oprire", "opriri")
        if self.ruta:
            text += f", {format_km(self.ruta.distanta_m)}, urcă {self.ruta.urcare_m:.0f} m"
        return text


@dataclass(frozen=True)
class Fisa:
    plan: Planificare
    plecare: datetime
    curieri: list[FisaCurier]

    @property
    def titlu(self) -> str:
        return f"Fișa de livrare, {self.plan.depozit.nume}"

    @property
    def rezumat(self) -> str:
        """Ziua, spusă într-o frază."""
        comenzi = sum(len(c.randuri) for c in self.curieri)
        text = f"{cu_numar(comenzi, 'comandă', 'comenzi')} pentru {cu_numar(len(self.curieri), 'curier', 'curieri')}"
        cu_ruta = [c for c in self.curieri if c.ruta]
        if not cu_ruta:
            return text + ". Rutele nu au fost calculate încă."
        ultimul = max(cu_ruta, key=lambda c: c.ruta.durata_s)
        return (f"{text}, {format_km(sum(c.ruta.distanta_m for c in cu_ruta))} în total. "
                f"Plecare la {ultimul.pleaca}, ultima întoarcere la {ultimul.intoarce}.")

    @property
    def vreme(self) -> str:
        m = self.plan.meteo
        if m is None:
            return "Vremea nu era disponibilă, așa că orele sunt calculate pentru vreme bună."
        plus = round((m.factor_penalizare - 1) * 100)
        return (f"{m.descriere}, {m.temperatura_c:.0f} °C, vânt de {m.vant_kmh:.0f} km/h. "
                + (f"Orele includ +{plus}% timp pe traseu din cauza vremii." if plus else "Vremea nu întârzie livrările."))


def pregateste(plan: Planificare, plecare: datetime) -> Fisa:
    comenzi = {c.id: c for c in plan.comenzi}

    curieri = []
    for i, zona in enumerate(plan.zone):
        ruta = plan.rute.get(zona.id)
        if ruta:
            orar = Orar(ruta, comenzi)
            randuri = [RandFisa(o.numar, o.comanda, ora(plecare, o.ajunge_s)) for o in orar.opriri]
        else:
            randuri = [RandFisa(k, comenzi[c], "") for k, c in enumerate(zona.id_comenzi, 1) if c in comenzi]
        curieri.append(FisaCurier(zona.id, config.CULORI_ZONE[i % len(config.CULORI_ZONE)], randuri, ruta,
                                  ora(plecare) if ruta else "", ora(plecare, ruta.durata_s) if ruta else ""))
    return Fisa(plan, plecare, curieri)
