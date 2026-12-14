"""
Generator TEST podataka.

Eva još nema dovoljno pravih oglasa, pa pravimo ~1.000 izmišljenih,
ali realističnih oglasa za poslove u Beogradu i okolini.

U podatke NAMERNO ubacujemo:
  1) "neurednost" koju standardizacija treba da popravi
     (Bgd/BEOGRAD/Земун, '060 123 4567', '20.12.2026.', '650 din'...)
  2) GREŠKE koje provere treba da pronađu (negativna satnica, datum u
     prošlosti, loš telefon, prazna polja, pogrešna kategorija...)
  3) DUPLIKATE: tačne kopije i skoro iste oglase.

Svaku ubačenu grešku i duplikat zapisujemo u posebne fajlove
(data/ubacene_greske.csv, data/ubaceni_duplikati.csv). To je "tačan odgovor"
sa kojim posle upoređujemo šta je alat pronašao -> tako merimo da li radi.

random.seed(42) znači da se svaki put dobiju ISTI podaci (ponovljivo).
Pokretanje:  python -m eva_dq.generisi_podatke
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

from eva_dq.sifarnici import KATEGORIJE, OPSTINE

random.seed(42)

FOLDER = Path(__file__).resolve().parent.parent / "data"
BROJ_OGLASA = 950          # osnovni oglasi; + duplikati = oko 1.000
DATUM_PROVERE = datetime(2026, 12, 13)

# ---------------------------------------------------------------
# Šabloni oglasa po kategoriji: (naslov, opis, satnica od-do)
# ---------------------------------------------------------------
SABLONI = {
    "utovar-istovar": [
        ("Utovar kamiona", "Potrebni radnici za utovar robe u kamion, palete i kutije.", (600, 900)),
        ("Istovar šlepera", "Istovar šlepera sa građevinskim materijalom, rad sa paletama.", (650, 900)),
        ("Radnici za istovar robe", "Istovar kombija i nošenje džakova do magacinske rampe.", (600, 850)),
        ("Pomoć pri utovaru", "Utovar nameštaja iz fabrike u kamione za isporuku.", (600, 850)),
    ],
    "magacin": [
        ("Popis robe u magacinu", "Godišnji popis inventara u magacinu, brojanje i unos na listu.", (550, 800)),
        ("Rad u magacinu", "Komisioniranje i pakovanje porudžbina u skladištu.", (550, 750)),
        ("Slaganje robe na police", "Slaganje robe na police i sređivanje lagera u magacinu.", (550, 750)),
        ("Inventar u prodavnici", "Popis artikala i inventar u prodavnici tokom noći.", (600, 800)),
    ],
    "selidbe": [
        ("Selidba stana", "Selidba dvosobnog stana, nošenje nameštaja sa trećeg sprata.", (700, 1000)),
        ("Pomoć oko selidbe", "Pomoć pri seljenju, rastavljanje ormara i nošenje kauča.", (700, 950)),
        ("Selidba kancelarije", "Preseljenje kancelarije, nošenje stolova i ormara do kombija.", (750, 1000)),
    ],
    "gradiliste": [
        ("Pomoćni radnik na gradilištu", "Pomoćni poslovi na gradilištu, nošenje cigli i mešanje betona.", (700, 1100)),
        ("Montaža skele", "Postavljanje i skidanje skele na stambenoj zgradi.", (800, 1100)),
        ("Iznošenje šuta", "Iznošenje šuta posle renoviranja, rad na gradilištu.", (700, 1000)),
    ],
    "ketering": [
        ("Konobar za svadbu", "Potrebni konobari za svadbu u subotu, posluživanje gostiju.", (600, 900)),
        ("Konobari za proslavu", "Konobari za firmsku proslavu, rad za šankom i posluživanje.", (600, 850)),
        ("Ketering pomoć", "Pomoć u keteringu na eventu, postavljanje stolova i banketa.", (600, 850)),
    ],
    "sezonski": [
        ("Berba jabuka", "Berba jabuka u voćnjaku, prevoz iz Beograda obezbeđen.", (500, 700)),
        ("Berba maline", "Sezonski posao: berba maline, rad od jutra.", (500, 650)),
        ("Rad u plasteniku", "Sezonski rad u plasteniku, sadnja i branje povrća.", (500, 650)),
    ],
    "drva": [
        ("Cepanje drva", "Cepanje i slaganje drva u dvorištu kuće, oko 5 metara drva.", (600, 900)),
        ("Slaganje drva", "Slaganje drva za ogrev u šupu, posao za dva radnika.", (600, 850)),
    ],
    "aerodrom": [
        ("Utovar prtljaga na aerodromu", "Rukovanje prtljagom na aerodromu Nikola Tesla, noćna smena.", (650, 900)),
        ("Rad u kargo terminalu", "Sortiranje paketa u cargo terminalu aerodroma.", (650, 900)),
        ("Pomoć na terminalu", "Pomoć putnicima sa koferima na terminalu aerodroma.", (650, 850)),
    ],
    "ostalo": [
        ("Promoter u tržnom centru", "Promocija novog proizvoda, deljenje flajera kupcima.", (500, 800)),
        ("Degustacija u marketu", "Hostese za degustaciju i promociju u marketu.", (500, 750)),
        ("Deljenje flajera", "Deljenje flajera po Novom Beogradu, rad na otvorenom.", (500, 700)),
        ("Čišćenje posle događaja", "Čišćenje sale i spremanje posle koncerta.", (550, 750)),
        ("Dostava letaka", "Ubacivanje letaka u poštanske sandučiće.", (500, 700)),
    ],
}

# Neki ljudi napišu oglas bez ikakvih detalja. Takav oglas ni čovek ni
# klasifikator ne mogu pouzdano da svrstaju - to je realan izvor promašaja.
NEJASNI_NASLOVI = ["Potreban radnik", "Hitno potrebni momci", "Posao za vikend", "Dnevnica"]
NEJASNI_OPISI = ["Posao na jedan dan, plaćanje odmah. Sve info telefonom.",
                 "Potrebna dva vredna momka, javite se.",
                 "Fizički posao, dobra dnevnica, detalji na telefon."]

# Gde se koja kategorija najčešće radi
OPSTINE_ZA_KATEGORIJU = {
    "aerodrom": ["Surčin"],
    "sezonski": ["Grocka", "Barajevo", "Sopot", "Mladenovac", "Obrenovac"],
    "drva": ["Sopot", "Barajevo", "Grocka", "Rakovica", "Čukarica", "Lazarevac"],
}
SVE_OPSTINE = list(OPSTINE.keys())

# Poslodavci (izmišljeni) i kategorije u kojima objavljuju.
# Prazna lista = privatno lice, može bilo šta.
POSLODAVCI_KATEGORIJE = {
    "Sava Logistika d.o.o.": ["utovar-istovar", "magacin"],
    "Magacin Centar": ["magacin", "utovar-istovar"],
    "Brzi Kombi Selidbe": ["selidbe"],
    "Gradnja Nova d.o.o.": ["gradiliste"],
    "Ketering Lipa": ["ketering"],
    "Agro Voćnjak": ["sezonski"],
    "Ogrev Plus": ["drva"],
    "Event Tim": ["ketering", "ostalo"],
    "Kargo Servis": ["aerodrom", "utovar-istovar"],
    "Dunav Trans": ["utovar-istovar"],
    "Market Sunce": ["magacin", "ostalo"],
    "Skladište Istok": ["magacin"],
    "Selidbe Pajić": ["selidbe"],
    "Zidar Plus": ["gradiliste"],
    "Banket Sala Ruža": ["ketering"],
    "Voćar Grocka": ["sezonski"],
    "Promo Agencija Klik": ["ostalo"],
    "Čista Sala": ["ostalo"],
    "Logistik Zemun": ["utovar-istovar", "magacin"],
    "Paleta d.o.o.": ["utovar-istovar"],
    "Stanogradnja": ["gradiliste"],
    "Svadbeni Salon Bela": ["ketering"],
    "Berba Tim": ["sezonski"],
    "Drvara Sopot": ["drva"],
    "Aero Pomoć": ["aerodrom"],
    "Flajer Tim": ["ostalo"],
    "Inventar Pro": ["magacin"],
    "Kamion Express": ["utovar-istovar", "selidbe"],
    "Renovacija Plus": ["gradiliste", "selidbe"],
    "Gala Ketering": ["ketering"],
    "Plastenik Obrenovac": ["sezonski"],
    "Petar M.": [], "Jelena S.": [], "Milan K.": [], "Ivana P.": [],
    "Nikola R.": [], "Dragan T.": [], "Marija V.": [], "Stefan J.": [], "Ana D.": [],
}


def napravi_telefon():
    """Nasumičan, ispravan srpski broj (mobilni ili fiksni 011)."""
    if random.random() < 0.85:
        return f"06{random.randint(0, 9)}{random.randint(1000000, 9999999)}"
    return f"011{random.randint(2000000, 4999999)}"


POSLODAVCI = [{"ime": ime, "telefon": napravi_telefon(), "kategorije": kat}
              for ime, kat in POSLODAVCI_KATEGORIJE.items()]

# ---------------------------------------------------------------
# "Neurednost" - različiti zapisi iste vrednosti (to NISU greške)
# ---------------------------------------------------------------
CIR = {"Zemun": "Земун", "Zvezdara": "Звездара", "Palilula": "Палилула",
       "Rakovica": "Раковица", "Voždovac": "Вождовац", "Čukarica": "Чукарица"}


def neuredna_opstina(opstina):
    izbor = random.random()
    if izbor < 0.15:
        return opstina.upper()
    if izbor < 0.30:
        return opstina.lower() + "  "
    if izbor < 0.40:
        return opstina.replace("š", "s").replace("č", "c").replace("ć", "c").replace("ž", "z")
    if izbor < 0.47 and opstina in CIR:
        return CIR[opstina]
    if izbor < 0.55 and OPSTINE[opstina]["alijasi"]:
        alijas = random.choice(OPSTINE[opstina]["alijasi"])
        return alijas.title() if opstina != "Novi Beograd" else random.choice(["N.Beograd", "N. Beograd", "NBGD", "Novi Bgd"])
    return opstina


def neuredna_kategorija(slug):
    podaci = KATEGORIJE[slug]
    izbor = random.random()
    if izbor < 0.15:
        return podaci["naziv"].upper()
    if izbor < 0.35 and podaci["alijasi"]:
        return random.choice(podaci["alijasi"])
    if izbor < 0.45:
        return slug
    return podaci["naziv"]


def neuredan_telefon(broj):
    """'0601234567' u raznim oblicima koje ljudi kucaju."""
    nacionalni = broj[1:]                  # bez nule
    izbor = random.random()
    if izbor < 0.25:
        return f"{broj[:3]} {broj[3:6]} {broj[6:]}"
    if izbor < 0.40:
        return "+381" + nacionalni
    if izbor < 0.50:
        return f"+381 {nacionalni[:2]} {nacionalni[2:]}"
    if izbor < 0.58:
        return f"{broj[:3]}/{broj[3:]}"
    if izbor < 0.63:
        return "381" + nacionalni
    return broj


def neuredan_datum(datum):
    izbor = random.random()
    if izbor < 0.35:
        return datum.strftime("%d.%m.%Y %H:%M")
    if izbor < 0.50:
        return datum.strftime("%d.%m.%Y. %H:%M")
    if izbor < 0.60:
        return datum.strftime("%d/%m/%Y %H:%M")
    if izbor < 0.65:
        return f"{datum.strftime('%d.%m.%Y')} {datum.hour}h"
    return datum.strftime("%Y-%m-%d %H:%M")


def neuredan_iznos(iznos):
    izbor = random.random()
    if izbor < 0.20:
        return f"{iznos} din"
    if izbor < 0.30:
        return f"{iznos} RSD"
    if iznos >= 1000 and izbor < 0.50:
        return f"{iznos:,}".replace(",", ".")      # 4000 -> '4.000'
    return str(iznos)


def neuredan_tip(tip):
    if tip == "HOURLY":
        return random.choice(["HOURLY", "HOURLY", "po satu", "satnica", "Po satu"])
    return random.choice(["FIXED", "FIXED", "fiksno", "ukupno", "za ceo posao"])


def neuredan_naslov(naslov):
    izbor = random.random()
    if izbor < 0.10:
        return naslov.upper() + "!!!"
    if izbor < 0.20:
        return "  " + naslov.replace(" ", "  ") + " "
    if izbor < 0.25:
        return "HITNO: " + naslov
    return naslov


# ---------------------------------------------------------------
# Pravljenje jednog ispravnog oglasa
# ---------------------------------------------------------------
zauzeti_termini = set()     # (poslodavac, datum) - da osnovni oglasi ne ispadnu slučajno duplikati


def napravi_oglas(broj):
    slug = random.choices(
        list(SABLONI.keys()),
        weights=[20, 14, 10, 10, 12, 8, 6, 10, 10],
    )[0]
    naslov, opis, (min_sat, max_sat) = random.choice(SABLONI[slug])
    if random.random() < 0.05:            # ~5% nejasnih oglasa
        naslov, opis = random.choice(NEJASNI_NASLOVI), random.choice(NEJASNI_OPISI)
    opstina = random.choice(OPSTINE_ZA_KATEGORIJU.get(slug, SVE_OPSTINE))

    kreiran = datetime(2026, 11, 15) + timedelta(days=random.randint(0, 27),
                                                 hours=random.randint(7, 22))
    while True:
        # firma koja radi tu vrstu posla, ili privatno lice (prazna lista)
        moguci = [p for p in POSLODAVCI if slug in p["kategorije"] or not p["kategorije"]]
        poslodavac = random.choice(moguci)
        najraniji = max(kreiran + timedelta(days=1), DATUM_PROVERE + timedelta(days=1))
        pocetak = najraniji.replace(hour=random.choice([6, 7, 8, 9, 14, 16, 18, 22]), minute=0) \
            + timedelta(days=random.randint(0, 45))
        termin = (poslodavac["ime"], pocetak.date())
        if termin not in zauzeti_termini:
            zauzeti_termini.add(termin)
            break

    if slug == "drva" and random.random() < 0.5:
        tip, iznos = "FIXED", random.randrange(3000, 8001, 500)
    elif slug == "selidbe" and random.random() < 0.3:
        tip, iznos = "FIXED", random.randrange(6000, 15001, 1000)
    else:
        tip, iznos = "HOURLY", random.randrange(min_sat, max_sat + 1, 50)

    return {
        "id": f"OG-{broj:05d}",
        "employer_name": poslodavac["ime"],
        "employer_phone": poslodavac["telefon"],
        "title": naslov,
        "description": opis,
        "category": slug,                 # zamenićemo neurednim zapisom
        "municipality": opstina,
        "starts_at": pocetak,
        "duration_hours": random.choice([4, 6, 8, 8, 8, 10]),
        "workers_needed": random.choice([1, 2, 2, 3, 4, 5, 6, 10]),
        "pay_type": tip,
        "pay_amount_rsd": iznos,
        "created_at": kreiran,
    }


# ---------------------------------------------------------------
# Ubacivanje grešaka. Svaka funkcija pokvari oglas i vrati tip greške.
# Tipovi su isti kao u provere.py.
# ---------------------------------------------------------------
def g_negativan_iznos(o):
    o["pay_amount_rsd"] = -abs(o["pay_amount_rsd"]); return "NEGATIVAN_ILI_NULA_IZNOS"

def g_nula_iznos(o):
    o["pay_amount_rsd"] = 0; return "NEGATIVAN_ILI_NULA_IZNOS"

def g_nerealna_satnica(o):
    o["pay_type"] = "HOURLY"
    o["pay_amount_rsd"] = random.choice([o["pay_amount_rsd"] * 10, 65, 80, 9000]); return "NEREALNA_SATNICA"

def g_datum_u_proslosti(o):
    o["created_at"] = datetime(2026, 11, 10, 10, 0)
    o["starts_at"] = datetime(2026, 12, random.randint(1, 11), 8, 0); return "DATUM_U_PROSLOSTI"

def g_pocetak_pre_objave(o):
    # posao počinje PRE nego što je oglas objavljen -> to je i datum u prošlosti
    o["starts_at"] = o["created_at"].replace(hour=8, minute=0) - timedelta(days=random.randint(1, 3))
    return ["POCETAK_PRE_OBJAVE", "DATUM_U_PROSLOSTI"]

def g_los_datum(o):
    o["starts_at"] = random.choice(["sutra ujutru", "32.12.2026", "po dogovoru", "2026-13-05"]); return "NEISPRAVAN_DATUM"

def g_los_telefon(o):
    o["employer_phone"] = random.choice(["12345", "060 12", "060 123 45 67 89 1", "zovi posle 17h", "0000000000"]); return "NEISPRAVAN_TELEFON"

def g_prazan_telefon(o):
    o["employer_phone"] = ""; return "PRAZNO_OBAVEZNO_POLJE"

def g_prazan_naslov(o):
    o["title"] = "   "; return "PRAZNO_OBAVEZNO_POLJE"

def g_nepoznata_opstina(o):
    o["municipality"] = random.choice(["Kragujevac", "Niš", "Novi Sad", "Kraljevo"]); return "NEPOZNATA_OPSTINA"

def g_samo_grad(o):
    o["municipality"] = random.choice(["Bgd", "beograd", "BEOGRAD", "Beograd"]); return "SAMO_GRAD_BEZ_OPSTINE"

def g_bez_kategorije(o):
    o["category"] = ""; return "NEDOSTAJE_KATEGORIJA"

def g_pogresna_kategorija(o):
    # izaberi kategoriju koja sigurno nije prava i nije "ostalo"
    pogresne = [k for k in KATEGORIJE if k not in (o["category"], "ostalo")]
    o["category"] = KATEGORIJE[random.choice(pogresne)]["naziv"]; return "KATEGORIJA_NE_ODGOVARA_OPISU"

def g_broj_radnika(o):
    o["workers_needed"] = random.choice([0, -2, 250]); return "NEISPRAVAN_BROJ_RADNIKA"

def g_trajanje(o):
    o["duration_hours"] = random.choice([0, 30, 48]); return "NEISPRAVNO_TRAJANJE"

def g_tip_placanja(o):
    o["pay_type"] = random.choice(["dogovor", "keš", "?"]); return "NEPOZNAT_TIP_PLACANJA"


GRESKE = [g_negativan_iznos, g_nula_iznos, g_nerealna_satnica, g_datum_u_proslosti,
          g_pocetak_pre_objave, g_los_datum, g_los_telefon, g_prazan_telefon,
          g_prazan_naslov, g_nepoznata_opstina, g_samo_grad, g_bez_kategorije,
          g_bez_kategorije, g_pogresna_kategorija, g_pogresna_kategorija,
          g_broj_radnika, g_trajanje, g_tip_placanja]


def u_tekst(oglas):
    """Pretvori čist oglas u "sirov" tekstualni red sa neurednošću."""
    red = dict(oglas)
    if red["category"] in KATEGORIJE:
        red["category"] = neuredna_kategorija(red["category"])
    if red["municipality"] in OPSTINE:
        red["municipality"] = neuredna_opstina(red["municipality"])
    if str(red["employer_phone"]).isdigit():
        red["employer_phone"] = neuredan_telefon(red["employer_phone"])
    if isinstance(red["starts_at"], datetime):
        red["starts_at"] = neuredan_datum(red["starts_at"])
    red["created_at"] = red["created_at"].strftime("%Y-%m-%d %H:%M")
    if isinstance(red["pay_amount_rsd"], int) and red["pay_amount_rsd"] > 0:
        red["pay_amount_rsd"] = neuredan_iznos(red["pay_amount_rsd"])
    if red["pay_type"] in ("HOURLY", "FIXED"):
        red["pay_type"] = neuredan_tip(red["pay_type"])
    if red["title"].strip():
        red["title"] = neuredan_naslov(red["title"])
    return red


def skoro_isti_naslov(naslov):
    """Mala izmena naslova: velika slova, interpunkcija, dodata reč, slovna greška."""
    izmene = [
        lambda n: n.lower() + "!!",
        lambda n: n + " - hitno",
        lambda n: "HITNO " + n.upper(),
        lambda n: n.replace("a", "", 1) if len(n) > 8 else n + "!",   # slovna greška
        lambda n: n + " (potrebno više radnika)",
    ]
    return random.choice(izmene)(naslov)


def generisi():
    FOLDER.mkdir(exist_ok=True)
    oglasi, tacne, greske, duplikati = [], [], [], []

    for broj in range(1, BROJ_OGLASA + 1):
        oglas = napravi_oglas(broj)
        prava_kategorija = oglas["category"]
        prava_opstina = oglas["municipality"]
        # ~22% oglasa dobije jednu grešku
        if random.random() < 0.22:
            tipovi = random.choice(GRESKE)(oglas)
            if isinstance(tipovi, str):
                tipovi = [tipovi]
            for tip in tipovi:
                greske.append({"id": oglas["id"], "tip_greske": tip})
        oglasi.append(oglas)
        tacne.append({"id": oglas["id"], "prava_kategorija": prava_kategorija,
                      "prava_opstina": prava_opstina})

    sirovi = [u_tekst(o) for o in oglasi]

    # --- duplikati: uzimamo samo oglase BEZ grešaka, da tačan odgovor bude jasan
    sa_greskom = {g["id"] for g in greske}
    kandidati = [o for o in oglasi if o["id"] not in sa_greskom]
    originali = random.sample(kandidati, 50)
    sledeci_broj = BROJ_OGLASA + 1
    for i, original in enumerate(originali):
        kopija_id = f"OG-{sledeci_broj:05d}"
        sledeci_broj += 1
        if i < 22:
            # TAČAN duplikat: isti sadržaj, samo nov id i malo kasnije vreme objave
            red = dict(next(s for s in sirovi if s["id"] == original["id"]))
            red["id"] = kopija_id
            red["created_at"] = (original["created_at"] + timedelta(minutes=random.randint(1, 90))).strftime("%Y-%m-%d %H:%M")
            tip = "TACAN"
        else:
            # SKORO ISTI: isti poslodavac i termin, malo drugačiji naslov i drugačiji zapis
            o = dict(original)
            o["id"] = kopija_id
            o["title"] = skoro_isti_naslov(o["title"])
            o["created_at"] = o["created_at"] + timedelta(hours=random.randint(1, 30))
            red = u_tekst(o)
            tip = "SKORO_ISTI"
        sirovi.append(red)
        duplikati.append({"id": kopija_id, "original_id": original["id"], "tip": tip})
        tacne.append({"id": kopija_id, "prava_kategorija": original["category"],
                      "prava_opstina": original["municipality"]})

    random.shuffle(sirovi)   # da duplikati ne stoje na kraju

    kolone = ["id", "employer_name", "employer_phone", "title", "description", "category",
              "municipality", "starts_at", "duration_hours", "workers_needed", "pay_type",
              "pay_amount_rsd", "created_at"]
    _upisi(FOLDER / "oglasi_sirovi.csv", kolone, sirovi)
    _upisi(FOLDER / "tacne_vrednosti.csv", ["id", "prava_kategorija", "prava_opstina"], tacne)
    _upisi(FOLDER / "ubacene_greske.csv", ["id", "tip_greske"], greske)
    _upisi(FOLDER / "ubaceni_duplikati.csv", ["id", "original_id", "tip"], duplikati)
    print(f"Napravljeno {len(sirovi)} oglasa, {len(greske)} ubačenih grešaka, "
          f"{len(duplikati)} duplikata -> {FOLDER}")


def _upisi(putanja, kolone, redovi):
    with open(putanja, "w", newline="", encoding="utf-8") as f:
        pisac = csv.DictWriter(f, fieldnames=kolone, extrasaction="ignore")
        pisac.writeheader()
        pisac.writerows(redovi)


if __name__ == "__main__":
    generisi()
