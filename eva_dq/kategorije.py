"""
Korak 4: "AI" PREDLOG KATEGORIJE

Kada oglas nema kategoriju (ili je kategorija sumnjiva), alat predloži
kategoriju na osnovu naslova i opisa.

Ovde koristimo JEDNOSTAVAN klasifikator po ključnim rečima:
za svaku kategoriju brojimo koliko njenih ključnih reči ima u tekstu,
i pobeđuje kategorija sa najviše pogodaka. Prednosti: radi bez interneta
i bez API ključa, i lako se objasni zašto je nešto predloženo.

Mesto gde bi išao pravi LLM (npr. Claude) je funkcija
predlozi_kategoriju_llm() dole. Bez obzira na metod, uvek radimo
RUČNU PROVERU UZORKA i merimo tačnost (vidi izvestaj.py).
"""
import re

from eva_dq.sifarnici import KATEGORIJE
from eva_dq.standardizacija import napravi_kljuc

KORISTI_LLM = False   # kad bi bio dostupan API ključ, ovo bi bilo True


def bodovi_po_kategoriji(naslov, opis):
    """
    Vrati rečnik  kategorija -> broj pogođenih ključnih reči.
    Ključna reč se traži kao POČETAK reči ('kamion' pogađa 'kamione',
    ali 'let' ne bi smeo da pogodi 'letaka' - zato 'let' nije ključna reč).
    """
    tekst = napravi_kljuc(f"{naslov} {opis}")
    bodovi = {}
    for slug, podaci in KATEGORIJE.items():
        pogoci = 0
        for rec in set(napravi_kljuc(r) for r in podaci["kljucne_reci"]):
            if re.search(r"\b" + re.escape(rec), tekst):
                pogoci += 1
        bodovi[slug] = pogoci
    return bodovi


def predlozi_kategoriju(naslov, opis):
    """
    Vrati (predlog, sigurnost).
    sigurnost = udeo bodova pobednika u svim bodovima (0 do 1).
    Ako nijedna ključna reč nije pogođena -> ('ostalo', 0.0).
    """
    if KORISTI_LLM:
        return predlozi_kategoriju_llm(naslov, opis)
    bodovi = bodovi_po_kategoriji(naslov, opis)
    najbolja = max(bodovi, key=bodovi.get)
    ukupno = sum(bodovi.values())
    if ukupno == 0:
        return "ostalo", 0.0
    return najbolja, round(bodovi[najbolja] / ukupno, 2)


def kategorija_ne_odgovara(data_kategorija, naslov, opis):
    """
    Da li upisana kategorija "ne odgovara opisu"?
    Pravilo: tekst jasno pripada drugoj kategoriji (bar 2 pogotka),
    a za upisanu kategoriju nema NIJEDNOG pogotka.
    Ovo je upozorenje za ručnu proveru, ne automatska izmena.
    """
    if not data_kategorija:
        return False
    bodovi = bodovi_po_kategoriji(naslov, opis)
    predlog = max(bodovi, key=bodovi.get)
    return predlog != data_kategorija and bodovi[predlog] >= 2 and bodovi.get(data_kategorija, 0) == 0


def predlozi_kategoriju_llm(naslov, opis):
    """
    OVDE BI IŠAO LLM (nije uključeno u ovaj projekat).

    Ideja:
      1. Pošalji modelu naslov i opis i LISTU dozvoljenih kategorija iz šifarnika.
      2. Traži da odgovori SAMO jednim slugom sa te liste (npr. 'aerodrom').
      3. Ako odgovor nije na listi -> tretiraj kao 'nepoznato' i pošalji na ručnu proveru.
      4. I dalje radi ručnu proveru uzorka i meri tačnost, kao i za klasifikator gore.

    Primer upita:
      "Ovo je oglas za posao. Naslov: {naslov}. Opis: {opis}.
       Izaberi tačno jednu kategoriju sa liste: utovar-istovar, magacin, ...
       Odgovori samo slugom kategorije."
    """
    raise NotImplementedError("LLM nije povezan; koristi se klasifikator po ključnim rečima.")
