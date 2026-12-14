from eva_dq.provere import proveri_tabelu
from eva_dq.standardizacija import standardizuj_tabelu
from tests.pomocne import oglas, tabela


def tipovi(**izmene):
    """Vrati skup tipova problema za jedan oglas sa datim izmenama."""
    df = standardizuj_tabelu(tabela(oglas(**izmene)))
    return set(proveri_tabelu(df)["tip"])


def test_ispravan_oglas_nema_problema():
    assert tipovi() == set()


def test_negativan_iznos():
    assert "NEGATIVAN_ILI_NULA_IZNOS" in tipovi(pay_amount_rsd="-700")


def test_nerealna_satnica():
    assert "NEREALNA_SATNICA" in tipovi(pay_amount_rsd="7000")
    assert "NEREALNA_SATNICA" in tipovi(pay_amount_rsd="80")


def test_fiksni_iznos_nije_satnica():
    # 5.000 din za ceo posao je u redu, iako bi kao satnica bilo previše
    assert tipovi(pay_type="fiksno", pay_amount_rsd="5.000") == set()


def test_datum_u_proslosti_i_pre_objave():
    t = tipovi(starts_at="2026-11-28 08:00")
    assert {"DATUM_U_PROSLOSTI", "POCETAK_PRE_OBJAVE"} <= t


def test_los_telefon_i_prazno_polje():
    assert "NEISPRAVAN_TELEFON" in tipovi(employer_phone="12345")
    assert "PRAZNO_OBAVEZNO_POLJE" in tipovi(employer_phone="")


def test_opstina():
    assert "NEPOZNATA_OPSTINA" in tipovi(municipality="Niš")
    assert "SAMO_GRAD_BEZ_OPSTINE" in tipovi(municipality="Bgd")


def test_kategorija_ne_odgovara_opisu():
    assert "KATEGORIJA_NE_ODGOVARA_OPISU" in tipovi(category="Ketering i događaji")


def test_broj_radnika_i_trajanje():
    assert "NEISPRAVAN_BROJ_RADNIKA" in tipovi(workers_needed="0")
    assert "NEISPRAVNO_TRAJANJE" in tipovi(duration_hours="30")
