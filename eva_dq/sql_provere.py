"""
SQL PROVERE (SQLite)

Iste provere kao u Pythonu, ali napisane u SQL-u (sql/provere.sql).
Ako Python i SQL daju isti broj, to je dodatna potvrda da je provera tačna.
SQLite je ugrađen u Python (modul sqlite3), ne treba ništa instalirati.
"""
import sqlite3
from pathlib import Path

import pandas as pd

from eva_dq.standardizacija import MAPA_OPSTINA, napravi_kljuc

SQL_FAJL = Path(__file__).resolve().parent.parent / "sql" / "provere.sql"


def ucitaj_upite(putanja=SQL_FAJL):
    """Podeli .sql fajl na upite po redu '-- naziv: ...'. Vrati rečnik naziv -> SQL."""
    upiti, naziv, linije = {}, None, []
    for linija in Path(putanja).read_text(encoding="utf-8").splitlines():
        if linija.startswith("-- naziv:"):
            if naziv:
                upiti[naziv] = "\n".join(linije)
            naziv, linije = linija.split(":", 1)[1].strip(), []
        elif naziv and not linija.startswith("--"):
            linije.append(linija)
    if naziv:
        upiti[naziv] = "\n".join(linije)
    return upiti


def napravi_bazu(sirovi, ocisceni, putanja=":memory:"):
    """Napravi SQLite bazu sa tri tabele i registruj funkciju kljuc()."""
    veza = sqlite3.connect(putanja)
    veza.create_function("kljuc", 1, napravi_kljuc)
    sirovi.to_sql("oglasi_sirovi", veza, index=False, if_exists="replace")

    tabela = ocisceni[["id", "telefon", "pocetak", "kreiran", "iznos_rsd", "tip_placanja",
                       "opstina", "kategorija"]].copy()
    for kolona in ["pocetak", "kreiran"]:
        tabela[kolona] = tabela[kolona].dt.strftime("%Y-%m-%d %H:%M:%S")
    tabela.to_sql("oglasi_ocisceni", veza, index=False, if_exists="replace")

    alijasi = pd.DataFrame(list(MAPA_OPSTINA.items()), columns=["kljuc", "opstina"])
    alijasi.to_sql("opstine_alijasi", veza, index=False, if_exists="replace")
    return veza


def pokreni_sql_provere(sirovi, ocisceni, putanja=":memory:"):
    """Pokreni sve upite i vrati rečnik naziv -> broj."""
    veza = napravi_bazu(sirovi, ocisceni, putanja)
    rezultati = {}
    for naziv, upit in ucitaj_upite().items():
        rezultati[naziv] = veza.execute(upit).fetchone()[0]
    veza.close()
    return rezultati
