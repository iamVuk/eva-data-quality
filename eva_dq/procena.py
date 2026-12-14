"""
PROCENA: da li alat stvarno radi?

Pošto smo podatke sami generisali, znamo TAČAN odgovor:
koje greške i duplikate smo ubacili i koja je prava kategorija svakog oglasa.
Ovde upoređujemo to sa onim što je alat pronašao.

  pronađeno tačno  = alat je našao grešku koju smo ubacili
  promašeno        = ubacili smo grešku, alat je nije našao
  lažna uzbuna     = alat prijavio grešku koju nismo ubacili
"""
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent.parent / "data"


def proceni_greske(problemi, folder=FOLDER):
    """Tabela po tipu greške: ubačeno, pronađeno tačno, promašeno, lažne uzbune."""
    ubacene = pd.read_csv(folder / "ubacene_greske.csv")
    ocekivano = set(zip(ubacene["id"], ubacene["tip_greske"]))
    nadjeno = set(zip(problemi["id"], problemi["tip"]))

    tipovi = sorted(set(t for _, t in ocekivano) | set(t for _, t in nadjeno))
    redovi = []
    for tip in tipovi:
        o = {par for par in ocekivano if par[1] == tip}
        n = {par for par in nadjeno if par[1] == tip}
        redovi.append({"tip": tip, "ubaceno": len(o), "pronadjeno_tacno": len(o & n),
                       "promaseno": len(o - n), "lazne_uzbune": len(n - o)})
    return pd.DataFrame(redovi)


def proceni_duplikate(duplikati, folder=FOLDER):
    """Koliko ubačenih duplikata je nađeno (po paru duplikat-original) i koliko lažnih."""
    ubaceni = pd.read_csv(folder / "ubaceni_duplikati.csv")
    redovi = []
    for tip in ["TACAN", "SKORO_ISTI"]:
        o = set(zip(ubaceni[ubaceni.tip == tip]["id"], ubaceni[ubaceni.tip == tip]["original_id"]))
        n = set(zip(duplikati[duplikati.tip == tip]["id"], duplikati[duplikati.tip == tip]["original_id"]))
        redovi.append({"tip": tip, "ubaceno": len(o), "pronadjeno_tacno": len(o & n),
                       "promaseno": len(o - n), "lazne_uzbune": len(n - o)})
    return pd.DataFrame(redovi)


def tacne_kategorije(folder=FOLDER):
    """Rečnik id -> prava kategorija (iz generatora)."""
    t = pd.read_csv(folder / "tacne_vrednosti.csv")
    return dict(zip(t["id"], t["prava_kategorija"]))
