from datetime import datetime

import pytest

from eva_dq.standardizacija import (napravi_kljuc, ocisti_tekst, standardizuj_datum,
                                    standardizuj_iznos, standardizuj_kategoriju,
                                    standardizuj_opstinu, standardizuj_telefon)


@pytest.mark.parametrize("ulaz", ["Zemun", "ZEMUN", "  zemun ", "Земун", "Batajnica"])
def test_opstina_razni_zapisi(ulaz):
    assert standardizuj_opstinu(ulaz) == ("Zemun", "Beograd")


@pytest.mark.parametrize("ulaz", ["N.Beograd", "N. Beograd", "NBGD", "novi beograd", "Novi Bgd"])
def test_novi_beograd(ulaz):
    assert standardizuj_opstinu(ulaz) == ("Novi Beograd", "Beograd")


def test_kvacice_se_vracaju():
    # bez kvačica u ulazu, sa kvačicama u izlazu
    assert standardizuj_opstinu("Vozdovac")[0] == "Voždovac"
    assert standardizuj_opstinu("cukarica")[0] == "Čukarica"


def test_samo_grad_i_nepoznato():
    assert standardizuj_opstinu("Bgd") == (None, "Beograd")
    assert standardizuj_opstinu("Kragujevac") == (None, None)


def test_kljuc():
    assert napravi_kljuc("  Šljaka, ĐAČKI posao! ") == "sljaka djacki posao"


@pytest.mark.parametrize("ulaz", ["Utovar i istovar", "UTOVAR I ISTOVAR", "utovar/istovar", "utovar-istovar"])
def test_kategorija(ulaz):
    assert standardizuj_kategoriju(ulaz) == "utovar-istovar"


def test_kategorija_prazna_ili_nepoznata():
    assert standardizuj_kategoriju("") is None
    assert standardizuj_kategoriju("vodoinstalater") is None


@pytest.mark.parametrize("ulaz", ["0601234567", "060 123 4567", "+381601234567",
                                  "+381 60 1234567", "381601234567", "060/1234567"])
def test_telefon_ispravan(ulaz):
    assert standardizuj_telefon(ulaz) == "+381601234567"


@pytest.mark.parametrize("ulaz", ["12345", "060 12", "zovi posle 17h", "0000000000", ""])
def test_telefon_neispravan(ulaz):
    assert standardizuj_telefon(ulaz) is None


@pytest.mark.parametrize("ulaz", ["2026-12-20 08:00", "20.12.2026 08:00", "20.12.2026. 08:00",
                                  "20/12/2026 08:00", "20.12.2026 8h"])
def test_datum(ulaz):
    assert standardizuj_datum(ulaz) == datetime(2026, 12, 20, 8, 0)


@pytest.mark.parametrize("ulaz", ["sutra ujutru", "32.12.2026", "2026-13-05"])
def test_datum_neispravan(ulaz):
    assert standardizuj_datum(ulaz) is None


def test_iznos():
    assert standardizuj_iznos("650 din") == 650
    assert standardizuj_iznos("4.000 RSD") == 4000
    assert standardizuj_iznos("-650") == -650
    assert standardizuj_iznos("dogovor") is None


def test_ocisti_tekst():
    assert ocisti_tekst("  UTOVAR   KAMIONA!!! ") == "Utovar kamiona!"
