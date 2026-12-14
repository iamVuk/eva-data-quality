"""
Korak 2: DUPLIKATI

Dve vrste:
  TACAN      - isti sadržaj u svim kolonama (osim id i vremena objave).
               Nađe se jednom pandas funkcijom: duplicated().
  SKORO_ISTI - isti poslodavac (telefon) i isti dan početka, a naslov i opis
               su "skoro isti" ('Utovar kamiona' vs 'HITNO UTOVAR KAMIONA').
               Sličnost merimo bibliotekom rapidfuzz (0 = različito, 100 = isto).

Da ne bismo poredili svaki oglas sa svakim (1.000 x 1.000 = milion parova),
poredimo samo oglase u istoj "grupi" (isti telefon + isti dan). To se zove blocking.
"""
import pandas as pd
from rapidfuzz import fuzz

from eva_dq.standardizacija import napravi_kljuc

KOLONE_SADRZAJA = ["employer_name", "employer_phone", "title", "description", "category",
                   "municipality", "starts_at", "duration_hours", "workers_needed",
                   "pay_type", "pay_amount_rsd"]
PRAG_NASLOV = 85   # minimalna sličnost naslova (0-100)
PRAG_OPIS = 85     # minimalna sličnost opisa (0-100)

# "Reči-šum" koje ljudi dodaju u naslov a ne menjaju posao ("HITNO: Utovar kamiona").
RECI_SUM = {"hitno", "potrebno", "vise", "radnika"}


def kljuc_naslova(naslov):
    """Ključ naslova bez reči-šuma: 'HITNO: Utovar kamiona!!' -> 'utovar kamiona'."""
    return " ".join(r for r in napravi_kljuc(naslov).split() if r not in RECI_SUM)


def nadji_tacne(df):
    """Vrati listu duplikata: (id, original_id). Starija objava je original."""
    sortirano = df.sort_values("kreiran")
    rezultat = []
    for _, grupa in sortirano.groupby(KOLONE_SADRZAJA, dropna=False):
        if len(grupa) > 1:
            original = grupa.iloc[0]["id"]
            for dup_id in grupa.iloc[1:]["id"]:
                rezultat.append({"id": dup_id, "original_id": original, "tip": "TACAN", "slicnost": 100})
    return rezultat


def nadji_skoro_iste(df, vec_nadjeni):
    """Vrati listu skoro istih oglasa, preskačući one koji su već tačni duplikati."""
    rezultat = []
    preostali = df[~df["id"].isin(vec_nadjeni) & df["telefon"].notna() & df["pocetak"].notna()].copy()
    preostali["dan"] = preostali["pocetak"].dt.date
    preostali = preostali.sort_values("kreiran")

    for _, grupa in preostali.groupby(["telefon", "dan"]):
        redovi = grupa.to_dict("records")
        oznaceni = set()
        for i in range(len(redovi)):
            for j in range(i + 1, len(redovi)):
                a, b = redovi[i], redovi[j]
                if b["id"] in oznaceni:
                    continue
                slicnost_naslova = fuzz.token_set_ratio(kljuc_naslova(a["naslov"]), kljuc_naslova(b["naslov"]))
                slicnost_opisa = fuzz.ratio(napravi_kljuc(a["opis"]), napravi_kljuc(b["opis"]))
                if slicnost_naslova >= PRAG_NASLOV and slicnost_opisa >= PRAG_OPIS:
                    oznaceni.add(b["id"])
                    rezultat.append({"id": b["id"], "original_id": a["id"], "tip": "SKORO_ISTI",
                                     "slicnost": round(min(slicnost_naslova, slicnost_opisa))})
    return rezultat


def nadji_duplikate(df):
    """Glavna funkcija: vrati tabelu svih duplikata."""
    tacni = nadji_tacne(df)
    skoro = nadji_skoro_iste(df, [d["id"] for d in tacni])
    return pd.DataFrame(tacni + skoro, columns=["id", "original_id", "tip", "slicnost"])
