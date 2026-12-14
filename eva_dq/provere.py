"""
Korak 3: PROVERE KVALITETA (pravila)

Svako pravilo je jedan "if". Kad oglas prekrši pravilo, upisujemo red u
tabelu problema: id oglasa, tip problema, ozbiljnost, kolona, vrednost, poruka.

Ozbiljnost:
  GREŠKA     - oglas ne sme da se objavi dok se ne ispravi
  UPOZORENJE - oglas može da prođe, ali treba ga pogledati (ili ga alat dopuni)
"""
from datetime import datetime

import pandas as pd

from eva_dq.kategorije import kategorija_ne_odgovara

# Granice su pretpostavke za ovu vrstu poslova i lako se menjaju na jednom mestu.
DATUM_PROVERE = datetime(2026, 12, 13)   # "danas" za proveru; fiksno da testovi daju isti rezultat
MIN_SATNICA, MAX_SATNICA = 300, 3000     # dinara po satu
MIN_FIKSNO, MAX_FIKSNO = 1000, 300000    # dinara za ceo posao
MAX_RADNIKA = 100
MAX_SATI = 16

UPOZORENJA = {"SAMO_GRAD_BEZ_OPSTINE", "NEDOSTAJE_KATEGORIJA", "KATEGORIJA_NE_ODGOVARA_OPISU"}

# Opis svakog tipa (koristi se u izveštaju i dokumentaciji)
OPISI_TIPOVA = {
    "PRAZNO_OBAVEZNO_POLJE": "Obavezno polje je prazno (naslov, telefon, opština, datum, iznos, tip plaćanja)",
    "NEPOZNATA_OPSTINA": "Opština nije u šifarniku",
    "SAMO_GRAD_BEZ_OPSTINE": "Upisan samo grad (npr. 'Bgd'), opština nepoznata",
    "NEPOZNATA_KATEGORIJA": "Kategorija nije u šifarniku",
    "NEDOSTAJE_KATEGORIJA": "Kategorija prazna - alat predlaže kategoriju",
    "KATEGORIJA_NE_ODGOVARA_OPISU": "Upisana kategorija ne odgovara naslovu i opisu",
    "NEISPRAVAN_TELEFON": "Telefon nije u ispravnom srpskom formatu",
    "NEISPRAVAN_DATUM": "Datum početka ne može da se pročita",
    "DATUM_U_PROSLOSTI": "Posao počinje pre datuma provere (oglas je istekao)",
    "POCETAK_PRE_OBJAVE": "Posao počinje pre nego što je oglas objavljen",
    "NEGATIVAN_ILI_NULA_IZNOS": "Iznos je 0 ili negativan",
    "NEREALNA_SATNICA": f"Satnica ispod {MIN_SATNICA} ili iznad {MAX_SATNICA} din",
    "NEREALAN_FIKSNI_IZNOS": f"Fiksni iznos ispod {MIN_FIKSNO} ili iznad {MAX_FIKSNO} din",
    "NEPOZNAT_TIP_PLACANJA": "Tip plaćanja nije 'po satu' ni 'fiksno'",
    "NEISPRAVAN_BROJ_RADNIKA": f"Broj radnika nije između 1 i {MAX_RADNIKA}",
    "NEISPRAVNO_TRAJANJE": f"Trajanje nije između 1 i {MAX_SATI} sati",
}


def prazno(vrednost):
    """Da li je vrednost prazna (None, NaN ili samo razmaci)?"""
    return vrednost is None or pd.isna(vrednost) or str(vrednost).strip() == ""


def proveri_oglas(red):
    """Proveri JEDAN oglas (red tabele). Vrati listu problema [(tip, kolona, vrednost)]."""
    problemi = []

    # 1) Prazna obavezna polja
    for kolona in ["title", "employer_phone", "municipality", "starts_at", "pay_amount_rsd", "pay_type"]:
        if prazno(red[kolona]):
            problemi.append(("PRAZNO_OBAVEZNO_POLJE", kolona, ""))

    # 2) Opština / grad
    if not prazno(red["municipality"]) and prazno(red["opstina"]):
        tip = "SAMO_GRAD_BEZ_OPSTINE" if red["grad"] == "Beograd" else "NEPOZNATA_OPSTINA"
        problemi.append((tip, "municipality", red["municipality"]))

    # 3) Kategorija
    if prazno(red["category"]):
        problemi.append(("NEDOSTAJE_KATEGORIJA", "category", ""))
    elif prazno(red["kategorija"]):
        problemi.append(("NEPOZNATA_KATEGORIJA", "category", red["category"]))
    elif kategorija_ne_odgovara(red["kategorija"], red["naslov"], red["opis"]):
        problemi.append(("KATEGORIJA_NE_ODGOVARA_OPISU", "category", red["category"]))

    # 4) Telefon
    if not prazno(red["employer_phone"]) and prazno(red["telefon"]):
        problemi.append(("NEISPRAVAN_TELEFON", "employer_phone", red["employer_phone"]))

    # 5) Datumi
    if not prazno(red["starts_at"]) and pd.isna(red["pocetak"]):
        problemi.append(("NEISPRAVAN_DATUM", "starts_at", red["starts_at"]))
    if not pd.isna(red["pocetak"]):
        if red["pocetak"] < DATUM_PROVERE:
            problemi.append(("DATUM_U_PROSLOSTI", "starts_at", red["starts_at"]))
        if not pd.isna(red["kreiran"]) and red["pocetak"] < red["kreiran"]:
            problemi.append(("POCETAK_PRE_OBJAVE", "starts_at", red["starts_at"]))

    # 6) Iznos i tip plaćanja
    iznos = red["iznos_rsd"]
    if not prazno(red["pay_type"]) and prazno(red["tip_placanja"]):
        problemi.append(("NEPOZNAT_TIP_PLACANJA", "pay_type", red["pay_type"]))
    if not pd.isna(iznos):
        if iznos <= 0:
            problemi.append(("NEGATIVAN_ILI_NULA_IZNOS", "pay_amount_rsd", red["pay_amount_rsd"]))
        elif red["tip_placanja"] == "HOURLY" and not (MIN_SATNICA <= iznos <= MAX_SATNICA):
            problemi.append(("NEREALNA_SATNICA", "pay_amount_rsd", red["pay_amount_rsd"]))
        elif red["tip_placanja"] == "FIXED" and not (MIN_FIKSNO <= iznos <= MAX_FIKSNO):
            problemi.append(("NEREALAN_FIKSNI_IZNOS", "pay_amount_rsd", red["pay_amount_rsd"]))

    # 7) Broj radnika i trajanje
    radnici = red["broj_radnika"]
    if pd.isna(radnici) or not (1 <= radnici <= MAX_RADNIKA):
        problemi.append(("NEISPRAVAN_BROJ_RADNIKA", "workers_needed", red["workers_needed"]))
    sati = red["trajanje_h"]
    if pd.isna(sati) or not (0 < sati <= MAX_SATI):
        problemi.append(("NEISPRAVNO_TRAJANJE", "duration_hours", red["duration_hours"]))

    return problemi


def proveri_tabelu(df):
    """Proveri sve oglase. Vrati tabelu problema (jedan red = jedan problem)."""
    redovi = []
    for _, red in df.iterrows():
        for tip, kolona, vrednost in proveri_oglas(red):
            redovi.append({
                "id": red["id"],
                "tip": tip,
                "ozbiljnost": "UPOZORENJE" if tip in UPOZORENJA else "GREŠKA",
                "kolona": kolona,
                "vrednost": vrednost,
                "poruka": OPISI_TIPOVA[tip],
            })
    return pd.DataFrame(redovi, columns=["id", "tip", "ozbiljnost", "kolona", "vrednost", "poruka"])
