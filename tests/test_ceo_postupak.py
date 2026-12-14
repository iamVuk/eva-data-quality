"""
Test celog postupka na generisanim podacima: alat mora da nađe ubačene greške
i duplikate, a SQL i Python provere moraju da daju iste brojeve.
"""
import pytest

from eva_dq.pokreni import ULAZ, pokreni


@pytest.fixture(scope="module")
def rezultat(tmp_path_factory):
    folder = tmp_path_factory.mktemp("izlaz")
    return pokreni(ulaz=ULAZ, izlaz=folder, uzorak_putanja=folder / "uzorak.csv")


def test_izvestaj_napravljen(rezultat, tmp_path_factory):
    assert len(rezultat["df"]) == 1000


def test_svi_duplikati_nadjeni(rezultat):
    p = rezultat["procena_duplikati"]
    assert p["promaseno"].sum() == 0 and p["lazne_uzbune"].sum() == 0


def test_greske_nadjene(rezultat):
    p = rezultat["procena_greske"]
    odziv = p["pronadjeno_tacno"].sum() / p["ubaceno"].sum()
    assert odziv >= 0.95                     # nađeno bar 95% ubačenih grešaka
    assert p["lazne_uzbune"].sum() == 0      # nijedna lažna uzbuna


def test_pravila_osim_kategorije_nalaze_sve(rezultat):
    # sve provere po pravilima su 100%; jedino poređenje kategorije sa opisom može da promaši
    p = rezultat["procena_greske"]
    ostalo = p[p["tip"] != "KATEGORIJA_NE_ODGOVARA_OPISU"]
    assert ostalo["promaseno"].sum() == 0


def test_python_i_sql_se_slazu(rezultat):
    assert rezultat["poredjenje"]["slaze_se"].all()


def test_tacnost_uzorka(rezultat):
    assert rezultat["uzorak"]["ukupno"] == 50
    assert rezultat["uzorak"]["tacnost"] >= 0.8
