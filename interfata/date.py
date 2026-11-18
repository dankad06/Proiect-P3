"""Punctul de legătură dintre interfață și modulele echipei."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Depozit:
    id: str
    nume: str


@dataclass(frozen=True)
class Comanda:
    id: str
    destinatie: str
    zona: str | None = None


class SursaDate:
    def depozite(self) -> list[Depozit]:
        return []

    def comenzi_pentru(self, id_depozit: str) -> list[Comanda]:
        return []
