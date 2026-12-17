"""Legătura dintre Modulul 1 (PostGIS) și interfața/meniul aplicației.

Clasa SursaPostGIS întoarce obiecte Depozit și Comanda (definite în
interfata/contracte.py), nu tupluri brute din baza de date.
"""
from baza_date.functii_spatiale import gaseste_cel_mai_apropiat_depozit
from baza_date.interogare import obtine_toate_depozitele, obtine_adrese_dupa_depozit
from interfata.contracte import Depozit, Comanda


def _depozit_din_rand(id_, nume, lat, lon):
    # ID-urile sunt text în contract (apar în selector, pe hartă și în tabele)
    return Depozit(id=str(id_), nume=nume, lat=float(lat), lon=float(lon))


def _comanda_din_rand(id_, adresa_text, lat, lon, cluster_id, id_depozit):
    # `cluster_id` rămâne în bază; zonele din aplicație le face gruparea (modulul 3) la cerere.
    return Comanda(id=str(id_), destinatie=adresa_text or f"Adresa {id_}", lat=float(lat), lon=float(lon),
                   id_depozit=str(id_depozit), stare="alocata")


class SursaPostGIS:
    def depozite(self):
        """Toate depozitele, ca listă de Depozit."""
        return [_depozit_din_rand(*rand) for rand in obtine_toate_depozitele()]

    def comenzi(self, id_depozit):
        """Comenzile alocate unui depozit, ca listă de Comanda."""
        return [_comanda_din_rand(*rand, id_depozit) for rand in obtine_adrese_dupa_depozit(int(id_depozit))]

    def depozit_cel_mai_apropiat(self, lat, lon):
        """Cel mai apropiat depozit de punctul (lat, lon), ca Depozit (None dacă nu există depozite)."""
        rand = gaseste_cel_mai_apropiat_depozit(lat, lon)
        if rand is None:
            return None
        id_, nume, _distanta_m, dep_lat, dep_lon = rand
        return _depozit_din_rand(id_, nume, dep_lat, dep_lon)
