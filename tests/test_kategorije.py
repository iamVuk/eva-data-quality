from eva_dq.kategorije import kategorija_ne_odgovara, predlozi_kategoriju


def test_predlog():
    assert predlozi_kategoriju("Berba jabuka", "Rad u voćnjaku")[0] == "sezonski"
    assert predlozi_kategoriju("Utovar prtljaga", "Noćna smena na aerodromu, terminal 2")[0] == "aerodrom"


def test_bez_kljucnih_reci_je_ostalo():
    assert predlozi_kategoriju("Dostava letaka", "Ubacivanje letaka u sandučiće") == ("ostalo", 0.0)


def test_ne_odgovara():
    assert kategorija_ne_odgovara("selidbe", "Konobar za svadbu", "Posluživanje gostiju")
    assert not kategorija_ne_odgovara("ketering", "Konobar za svadbu", "Posluživanje gostiju")


def test_tacnost_iz_rucne_provere():
    import pandas as pd
    from eva_dq.pokreni import tacnost_uzorka
    uzorak = pd.DataFrame({
        "id": ["A", "B", "C", "D"], "naslov": [""] * 4, "opis": [""] * 4,
        "predlog_alata": ["aerodrom", "drva", "selidbe", "ostalo"],
        "rucna_kategorija": ["aerodrom", "Drva ", "magacin", "ostalo"],   # čovek: 3 od 4 tačno
    })
    t = tacnost_uzorka(uzorak)
    assert t["pogodjeno"] == 3 and t["tacnost"] == 0.75 and t["izvor"].startswith("ručna")
