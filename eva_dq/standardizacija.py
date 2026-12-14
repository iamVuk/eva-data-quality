"""
Korak 1: STANDARDIZACIJA

Isti podatak ljudi upišu na deset načina: "Bgd", "beograd", "BEOGRAD ",
"Земун", "N.Beograd". Ovde sve te oblike svodimo na jednu, pravu vrednost
iz šifarnika, i čistimo telefone, datume i iznose.

Važno pravilo: funkcije ovde NE bacaju greške. Ako nešto ne mogu da
prepoznaju, vrate None (prazno), a provere.py posle prijavi grešku.
Tako jedna loša vrednost ne zaustavi obradu 1.000 oglasa.
"""
import re
from datetime import datetime

import pandas as pd

from eva_dq.sifarnici import KATEGORIJE, OPSTINE, SAMO_GRAD

# Ćirilica -> latinica (neki oglasi stižu ćirilicom)
CIRILICA = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e", "ж": "ž",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "ć", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "č", "џ": "dž", "ш": "š",
}

# Slova sa kvačicama -> bez kvačica (samo za KLJUČ poređenja, ne za prikaz!)
BEZ_KVACICA = {"š": "s", "đ": "dj", "č": "c", "ć": "c", "ž": "z"}


def u_latinicu(tekst):
    """Prebaci ćirilicu u latinicu. 'Земун' -> 'Zemun'."""
    rezultat = ""
    for slovo in tekst:
        malo = slovo.lower()
        if malo in CIRILICA:
            novo = CIRILICA[malo]
            # sačuvaj veliko početno slovo
            rezultat += novo.capitalize() if slovo != malo else novo
        else:
            rezultat += slovo
    return rezultat


def napravi_kljuc(tekst):
    """
    Napravi "ključ" za poređenje: mala slova, latinica, bez kvačica,
    bez interpunkcije, jedan razmak između reči.

    '  N.Beograd ' -> 'n beograd'      'ZEMUN' -> 'zemun'      'Земун' -> 'zemun'
    Dve vrednosti su "iste" ako imaju isti ključ.
    """
    if tekst is None or pd.isna(tekst):
        return ""
    tekst = u_latinicu(str(tekst)).lower()
    for sa, bez in BEZ_KVACICA.items():
        tekst = tekst.replace(sa, bez)
    tekst = re.sub(r"[^a-z0-9]+", " ", tekst)   # sve što nije slovo/broj -> razmak
    return tekst.strip()


def _napravi_mapu(sifarnik, dodatni_kljuc=None):
    """Od šifarnika napravi rečnik  ključ -> prava vrednost."""
    mapa = {}
    for prava_vrednost, podaci in sifarnik.items():
        mapa[napravi_kljuc(prava_vrednost)] = prava_vrednost
        if dodatni_kljuc:
            mapa[napravi_kljuc(podaci[dodatni_kljuc])] = prava_vrednost
        for alijas in podaci["alijasi"]:
            mapa[napravi_kljuc(alijas)] = prava_vrednost
    return mapa


MAPA_OPSTINA = _napravi_mapu(OPSTINE)
MAPA_KATEGORIJA = _napravi_mapu(KATEGORIJE, dodatni_kljuc="naziv")


def standardizuj_opstinu(vrednost):
    """
    Vrati (opština, grad).
    'N.Beograd' -> ('Novi Beograd', 'Beograd')
    'Bgd'       -> (None, 'Beograd')   znamo grad, ne znamo opštinu
    'Kragujevac'-> (None, None)        nije u šifarniku
    """
    kljuc = napravi_kljuc(vrednost)
    if kljuc in MAPA_OPSTINA:
        opstina = MAPA_OPSTINA[kljuc]
        return opstina, OPSTINE[opstina]["grad"]
    if kljuc in SAMO_GRAD:
        return None, "Beograd"
    return None, None


def standardizuj_kategoriju(vrednost):
    """'UTOVAR / ISTOVAR' -> 'utovar-istovar'. Nepoznato ili prazno -> None."""
    return MAPA_KATEGORIJA.get(napravi_kljuc(vrednost))


def ocisti_tekst(tekst):
    """
    Očisti naslov/opis: višak razmaka, a naslov napisan SVE VELIKIM SLOVIMA
    prebaci u normalan oblik ('HITNO UTOVAR' -> 'Hitno utovar').
    """
    if tekst is None or pd.isna(tekst):
        return ""
    tekst = re.sub(r"\s+", " ", str(tekst)).strip()
    tekst = re.sub(r"!{2,}", "!", tekst)          # '!!!!' -> '!'
    slova = [s for s in tekst if s.isalpha()]
    if slova and all(s.isupper() for s in slova) and len(slova) > 3:
        tekst = tekst.capitalize()
    return tekst


def standardizuj_telefon(vrednost):
    """
    Svedi telefon na međunarodni oblik +381XXXXXXXXX.
    '060 123 4567' / '+381 60 1234567' / '381601234567' -> '+381601234567'
    Ako broj ne liči na srpski broj -> None.

    Pravilo: posle '0' (ili posle '381') ide 8 ili 9 cifara,
    a prva od njih ne sme biti 0.
    """
    if vrednost is None or pd.isna(vrednost):
        return None
    tekst = str(vrednost).strip()
    if re.search(r"[A-Za-z]", tekst):      # slova u broju -> sigurno loše
        return None
    cifre = re.sub(r"\D", "", tekst)        # zadrži samo cifre
    if cifre.startswith("00381"):
        cifre = cifre[5:]
    elif cifre.startswith("381"):
        cifre = cifre[3:]
    elif cifre.startswith("0"):
        cifre = cifre[1:]
    else:
        return None
    if len(cifre) in (8, 9) and not cifre.startswith("0"):
        return "+381" + cifre
    return None


# Formati datuma koje smo videli u podacima
FORMATI_DATUMA = [
    "%Y-%m-%d %H:%M",     # 2026-12-20 08:00
    "%d.%m.%Y %H:%M",     # 20.12.2026 08:00
    "%d.%m.%Y. %H:%M",    # 20.12.2026. 08:00
    "%d.%m.%Y.",          # 20.12.2026.
    "%d.%m.%Y",           # 20.12.2026
    "%d/%m/%Y %H:%M",     # 20/12/2026 08:00
    "%Y-%m-%d",           # 2026-12-20
]


def standardizuj_datum(vrednost):
    """Pretvori tekst u datum i vreme. Ako nijedan format ne odgovara -> None."""
    if vrednost is None or pd.isna(vrednost):
        return None
    tekst = re.sub(r"\s+", " ", str(vrednost)).strip()
    tekst = re.sub(r"(\d{1,2})h$", r"\1:00", tekst)   # '8h' -> '8:00'
    for format_datuma in FORMATI_DATUMA:
        try:
            return datetime.strptime(tekst, format_datuma)
        except ValueError:
            continue
    return None


def standardizuj_iznos(vrednost):
    """
    Pretvori iznos u ceo broj dinara (na Evi je novac uvek integer).
    '650 din' -> 650     '4.000 RSD' -> 4000     '-650' -> -650     'dogovor' -> None
    Tačka i zarez se tretiraju kao razdvajanje hiljada (4.000 = 4000).
    """
    if vrednost is None or pd.isna(vrednost):
        return None
    tekst = str(vrednost).lower().replace("din", "").replace("rsd", "")
    tekst = tekst.replace(".", "").replace(",", "").replace(" ", "")
    if re.fullmatch(r"-?\d+", tekst):
        return int(tekst)
    return None


def standardizuj_broj(vrednost):
    """'3' -> 3, ' 3 ' -> 3, 'tri' -> None. Za broj radnika i trajanje u satima."""
    if vrednost is None or pd.isna(vrednost):
        return None
    tekst = str(vrednost).strip().replace(",", ".")
    try:
        broj = float(tekst)
    except ValueError:
        return None
    return int(broj) if broj == int(broj) else broj


def standardizuj_tip_placanja(vrednost):
    """'po satu' / 'satnica' / 'HOURLY' -> 'HOURLY';  'fiksno' / 'ukupno' -> 'FIXED'."""
    kljuc = napravi_kljuc(vrednost)
    if kljuc in ("hourly", "po satu", "satnica", "sat", "h"):
        return "HOURLY"
    if kljuc in ("fixed", "fiksno", "ukupno", "za ceo posao", "paušal", "pausal"):
        return "FIXED"
    return None


def standardizuj_tabelu(sirovi):
    """
    Primeni sve funkcije gore na celu tabelu.
    Sirove kolone ostaju (da se vidi šta je bilo), a dodaju se očišćene.
    """
    df = sirovi.copy()
    df["naslov"] = df["title"].apply(ocisti_tekst)
    df["opis"] = df["description"].apply(ocisti_tekst)
    df["poslodavac"] = df["employer_name"].apply(ocisti_tekst)

    opstine_i_gradovi = df["municipality"].apply(standardizuj_opstinu)
    df["opstina"] = [par[0] for par in opstine_i_gradovi]
    df["grad"] = [par[1] for par in opstine_i_gradovi]

    df["kategorija"] = df["category"].apply(standardizuj_kategoriju)
    df["telefon"] = df["employer_phone"].apply(standardizuj_telefon)
    df["pocetak"] = df["starts_at"].apply(standardizuj_datum)
    df["kreiran"] = df["created_at"].apply(standardizuj_datum)
    df["iznos_rsd"] = df["pay_amount_rsd"].apply(standardizuj_iznos)
    df["tip_placanja"] = df["pay_type"].apply(standardizuj_tip_placanja)
    df["broj_radnika"] = df["workers_needed"].apply(standardizuj_broj)
    df["trajanje_h"] = df["duration_hours"].apply(standardizuj_broj)
    return df
