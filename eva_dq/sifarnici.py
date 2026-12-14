"""
Šifarnici (liste dozvoljenih vrednosti) za Evu.

Šifarnik je kao tabela u bazi sa kojom se svaki oglas mora "poklopiti".
Na Evi su to tabele `municipalities` (opštine) i `job_categories` (vrste posla).
Ovde ih držimo kao obične Python rečnike da bi kod bio jednostavan.

Za svaku pravu vrednost imamo i listu ALIJASA: pogrešnih ili skraćenih
oblika koje ljudi stvarno kucaju ("Bgd", "N.Beograd", "Земун"...).
Alijasi se upoređuju preko "ključa" (vidi standardizacija.napravi_kljuc),
pa ne moramo da pišemo sve kombinacije velikih/malih slova i kvačica.
"""

# ---------------------------------------------------------------
# Opštine: prava vrednost -> grad + alijasi
# Seed na Evi su beogradske opštine; dodali smo i dva mesta iz okoline.
# ---------------------------------------------------------------
OPSTINE = {
    "Barajevo":     {"grad": "Beograd", "alijasi": []},
    "Voždovac":     {"grad": "Beograd", "alijasi": ["vozdovac", "vozd", "banjica"]},
    "Vračar":       {"grad": "Beograd", "alijasi": ["vracar"]},
    "Grocka":       {"grad": "Beograd", "alijasi": []},
    "Zvezdara":     {"grad": "Beograd", "alijasi": ["mirijevo"]},
    "Zemun":        {"grad": "Beograd", "alijasi": ["batajnica", "zemun polje"]},
    "Lazarevac":    {"grad": "Beograd", "alijasi": []},
    "Mladenovac":   {"grad": "Beograd", "alijasi": []},
    "Novi Beograd": {"grad": "Beograd", "alijasi": ["n beograd", "nbgd", "n bgd", "novi bgd", "blokovi"]},
    "Obrenovac":    {"grad": "Beograd", "alijasi": []},
    "Palilula":     {"grad": "Beograd", "alijasi": ["karaburma", "borca"]},
    "Rakovica":     {"grad": "Beograd", "alijasi": []},
    "Savski venac": {"grad": "Beograd", "alijasi": ["savski", "senjak", "dedinje"]},
    "Sopot":        {"grad": "Beograd", "alijasi": []},
    "Stari grad":   {"grad": "Beograd", "alijasi": ["dorcol", "centar"]},
    "Surčin":       {"grad": "Beograd", "alijasi": ["surcin", "aerodrom nikola tesla", "aerodrom"]},
    "Čukarica":     {"grad": "Beograd", "alijasi": ["cukarica", "banovo brdo", "zarkovo"]},
    # okolina Beograda
    "Pančevo":      {"grad": "Pančevo", "alijasi": ["pancevo"]},
    "Stara Pazova": {"grad": "Stara Pazova", "alijasi": ["pazova", "st pazova"]},
}

# Kad neko napiše samo "Beograd" / "Bgd", ne znamo opštinu.
# To nije greška u gradu, ali opština ostaje nepoznata -> upozorenje.
SAMO_GRAD = ["beograd", "bgd", "bg", "beograd grad"]

# ---------------------------------------------------------------
# Kategorije poslova: slug (kratka šifra) -> naziv + alijasi + ključne reči
#
# Ključne reči koristi "AI" deo (kategorije.py) da predloži kategoriju
# kada je polje prazno, ili da proveri da li kategorija odgovara opisu.
# ---------------------------------------------------------------
KATEGORIJE = {
    "utovar-istovar": {
        "naziv": "Utovar i istovar",
        "alijasi": ["utovar", "istovar", "utovar istovar", "utovar/istovar", "fizicki poslovi"],
        "kljucne_reci": ["utovar", "istovar", "kamion", "sleper", "paleta", "palete",
                         "dzakov", "kombi", "rampa", "nosenje"],
    },
    "magacin": {
        "naziv": "Magacin i inventar",
        "alijasi": ["magacin", "inventar", "popis", "magacin i inventar", "skladiste"],
        "kljucne_reci": ["magacin", "inventar", "popis", "skladist", "komisioniranje",
                         "pakovanje", "polic", "lager"],
    },
    "selidbe": {
        "naziv": "Selidbe",
        "alijasi": ["selidba", "selidbe", "preseljenje"],
        "kljucne_reci": ["selidb", "seljenje", "preseljenje", "namestaj", "nameštaj",
                         "stan", "sprat", "ormar", "kauc"],
    },
    "gradiliste": {
        "naziv": "Gradilište",
        "alijasi": ["gradiliste", "gradjevina", "skela", "gradjevinski radovi"],
        "kljucne_reci": ["gradilist", "skel", "mesanje", "beton", "cigl", "zidar",
                         "armatur", "gradjevin", "sut"],
    },
    "ketering": {
        "naziv": "Ketering i događaji",
        "alijasi": ["ketering", "catering", "dogadjaji", "ketering i dogadjaji", "konobar", "svadbe"],
        "kljucne_reci": ["konobar", "ketering", "catering", "svadb", "proslav", "event",
                         "dogadjaj", "sank", "posluzivanje", "banket"],
    },
    "sezonski": {
        "naziv": "Sezonski poslovi",
        "alijasi": ["sezonski", "sezonski poslovi", "berba", "poljoprivreda"],
        "kljucne_reci": ["berb", "malin", "jabuk", "voc", "njiv", "sezon", "plastenik",
                         "kukuruz", "groz"],
    },
    "drva": {
        "naziv": "Drva",
        "alijasi": ["drva", "cepanje drva", "ogrev"],
        "kljucne_reci": ["drva", "cepanj", "cepa", "ogrev", "slaganje drva", "testera",
                         "metar drva"],
    },
    "aerodrom": {
        "naziv": "Aerodrom",
        "alijasi": ["aerodrom", "aerodromski poslovi", "prtljag"],
        "kljucne_reci": ["aerodrom", "prtljag", "kofer", "terminal", "avion",
                         "cargo", "kargo"],
    },
    "ostalo": {
        "naziv": "Ostalo",
        "alijasi": ["ostalo", "razno", "drugo"],
        "kljucne_reci": [],
    },
}

# Reči koje se često pojavljuju u "Ostalo" a mogle bi da budu nova kategorija.
# Koristi se u izveštaju u delu "Predlozi za šifarnik".
KANDIDATI_ZA_NOVU_KATEGORIJU = {
    "Promocije i deljenje flajera": ["promocij", "promoter", "flajer", "degustacij", "hostes"],
    "Čišćenje": ["ciscenj", "spremanj", "pranje", "higijen"],
}
