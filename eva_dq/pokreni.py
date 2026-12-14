"""
GLAVNI PROGRAM - pokreće ceo postupak redom:

  1. učitaj sirove oglase (CSV)
  2. standardizuj (opštine, kategorije, telefoni, datumi, iznosi)
  3. nađi duplikate (tačne i skoro iste)
  4. proveri greške po pravilima
  5. predloži kategoriju gde nedostaje (AI deo) + uzorak od 50 za ručnu proveru
  6. ponovi ključne provere u SQL-u i uporedi brojeve sa Pythonom
  7. uporedi sa ubačenim greškama (procena) i napravi izveštaj (CSV + HTML)

Pokretanje (iz glavnog foldera projekta):
    python -m eva_dq.pokreni
"""
import random
from pathlib import Path

import pandas as pd

from eva_dq import izvestaj
from eva_dq.duplikati import nadji_duplikate
from eva_dq.kategorije import predlozi_kategoriju
from eva_dq.procena import proceni_duplikate, proceni_greske, tacne_kategorije
from eva_dq.provere import proveri_tabelu
from eva_dq.sql_provere import pokreni_sql_provere
from eva_dq.standardizacija import standardizuj_tabelu

KOREN = Path(__file__).resolve().parent.parent
ULAZ = KOREN / "data" / "oglasi_sirovi.csv"
UZORAK = KOREN / "data" / "uzorak_rucna_provera.csv"
IZLAZ = KOREN / "izvestaj"
VELICINA_UZORKA = 50


def ucitaj(putanja=ULAZ):
    """Sve kolone čitamo kao TEKST, a prazna polja ostaju prazan string (ne NaN)."""
    return pd.read_csv(putanja, dtype=str, keep_default_na=False)


def dodaj_predloge_kategorija(df):
    """Za svaki oglas izračunaj predlog kategorije; popuni samo gde kategorija nedostaje."""
    predlozi = [predlozi_kategoriju(n, o) for n, o in zip(df["naslov"], df["opis"])]
    df["predlog_kategorije"] = [p[0] for p in predlozi]
    df["sigurnost_predloga"] = [p[1] for p in predlozi]
    nedostaje = df["kategorija"].isna()
    df["kategorija_konacna"] = df["kategorija"].where(~nedostaje, df["predlog_kategorije"])
    df["izvor_kategorije"] = ["AI predlog" if n else "upisano" for n in nedostaje]
    return df


def napravi_uzorak(df, duplikati_ids, putanja=UZORAK):
    """
    Uzorak od 50 oglasa za RUČNU proveru predloga kategorije:
    svi oglasi bez kategorije + nasumični ostali (bez duplikata), do 50.
    Ako fajl već postoji, zadržavamo ga, da se ne izgube ručne ocene.
    Kolonu 'rucna_kategorija' popunjava čovek (slug kategorije, npr. 'aerodrom').
    """
    if putanja.exists():
        # sep=None: prepoznaje i zarez i tačku-zarez (Excel na srpskom čuva sa ';')
        uzorak = pd.read_csv(putanja, dtype=str, keep_default_na=False, sep=None,
                             engine="python", encoding="utf-8-sig")
    else:
        bez = df[df["kategorija"].isna() & ~df["id"].isin(duplikati_ids)]["id"].tolist()
        ostali = df[df["kategorija"].notna() & ~df["id"].isin(duplikati_ids)]["id"].tolist()
        random.seed(7)
        izabrani = bez + random.sample(ostali, VELICINA_UZORKA - len(bez))
        uzorak = df[df["id"].isin(izabrani)][["id", "naslov", "opis"]].copy()
        uzorak["rucna_kategorija"] = ""
    # predlog se uvek računa iznova (ako promenimo pravila, vidi se nova tačnost)
    po_id = df.set_index("id")
    uzorak["predlog_alata"] = uzorak["id"].map(po_id["predlog_kategorije"])
    uzorak = uzorak[["id", "naslov", "opis", "predlog_alata", "rucna_kategorija"]]
    uzorak.to_csv(putanja, index=False, encoding="utf-8-sig")   # -sig da Excel pravilno prikaže š, ž, č...
    return uzorak


def tacnost_uzorka(uzorak):
    """
    Tačnost = koliko predloga je tačno / veličina uzorka.
    Ako je čovek popunio 'rucna_kategorija' za ceo uzorak -> poredimo sa tim.
    Inače poredimo sa poznatim tačnim vrednostima iz generatora (sintetički podaci).
    """
    rucno = uzorak["rucna_kategorija"].str.strip().str.lower()
    if (rucno != "").all():
        tacno, izvor = rucno, "ručna provera (kolona rucna_kategorija)"
    else:
        tacno, izvor = uzorak["id"].map(tacne_kategorije()), "poznate tačne vrednosti iz generatora"
    pogodjeno = int((uzorak["predlog_alata"] == tacno).sum())
    return {"pogodjeno": pogodjeno, "ukupno": len(uzorak),
            "tacnost": round(pogodjeno / len(uzorak), 2), "izvor": izvor,
            "promasaji": uzorak[uzorak["predlog_alata"] != tacno].assign(tacna=tacno)}


def uporedi_python_i_sql(df, problemi, duplikati, sql):
    """Napravi tabelu: ista provera u Pythonu i u SQL-u, i da li se brojevi slažu."""
    def broj(tip, kolona=None):
        p = problemi[problemi["tip"] == tip]
        if kolona:
            p = p[p["kolona"] == kolona]
        return len(p)

    parovi = [
        ("Tačni duplikati", int((duplikati["tip"] == "TACAN").sum()), sql["tacni_duplikati"]),
        ("Prazan naslov", broj("PRAZNO_OBAVEZNO_POLJE", "title"), sql["prazan_naslov"]),
        ("Prazan telefon", broj("PRAZNO_OBAVEZNO_POLJE", "employer_phone"), sql["prazan_telefon"]),
        ("Prazna kategorija", broj("NEDOSTAJE_KATEGORIJA"), sql["prazna_kategorija"]),
        ("Nepoznata opština", broj("NEPOZNATA_OPSTINA"), sql["nepoznata_opstina"]),
        ("Iznos 0 ili negativan", broj("NEGATIVAN_ILI_NULA_IZNOS"), sql["negativan_ili_nula_iznos"]),
        ("Datum u prošlosti", broj("DATUM_U_PROSLOSTI"), sql["datum_u_proslosti"]),
        ("Početak pre objave", broj("POCETAK_PRE_OBJAVE"), sql["pocetak_pre_objave"]),
        ("Nerealna satnica", broj("NEREALNA_SATNICA"), sql["nerealna_satnica"]),
    ]
    tabela = pd.DataFrame(parovi, columns=["provera", "python", "sql"])
    tabela["slaze_se"] = tabela["python"] == tabela["sql"]
    return tabela


def pokreni(ulaz=ULAZ, izlaz=IZLAZ, uzorak_putanja=UZORAK, uradi_procenu=True):
    izlaz.mkdir(exist_ok=True)
    sirovi = ucitaj(ulaz)
    df = standardizuj_tabelu(sirovi)
    duplikati = nadji_duplikate(df)
    problemi = proveri_tabelu(df)
    df = dodaj_predloge_kategorija(df)
    uzorak = napravi_uzorak(df, duplikati["id"].tolist(), uzorak_putanja)
    sql = pokreni_sql_provere(sirovi, df, str(izlaz / "eva_provere.db"))
    poredjenje = uporedi_python_i_sql(df, problemi, duplikati, sql)

    # Oglas je spreman za objavu ako nema nijednu GREŠKU i nije duplikat
    sa_greskom = set(problemi[problemi["ozbiljnost"] == "GREŠKA"]["id"])
    df["je_duplikat"] = df["id"].isin(duplikati["id"])
    df["broj_problema"] = df["id"].map(problemi["id"].value_counts()).fillna(0).astype(int)
    df["spreman_za_objavu"] = ~df["id"].isin(sa_greskom) & ~df["je_duplikat"]

    rezultat = {
        "sirovi": sirovi, "df": df, "duplikati": duplikati, "problemi": problemi,
        "uzorak": tacnost_uzorka(uzorak), "sql": sql, "poredjenje": poredjenje,
    }
    if uradi_procenu:
        rezultat["procena_greske"] = proceni_greske(problemi)
        rezultat["procena_duplikati"] = proceni_duplikate(duplikati)
        # tačnost klasifikatora na SVIM oglasima (predlog samo iz teksta vs prava kategorija)
        prave = df["id"].map(tacne_kategorije())
        rezultat["tacnost_svi"] = round(float((df["predlog_kategorije"] == prave).mean()), 3)

    izvestaj.sacuvaj_csv(rezultat, izlaz)
    izvestaj.sacuvaj_html(rezultat, izlaz / "izvestaj.html")
    izvestaj.ispisi_sazetak(rezultat)
    return rezultat


if __name__ == "__main__":
    pokreni()
