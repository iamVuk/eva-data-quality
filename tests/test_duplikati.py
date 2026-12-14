from eva_dq.duplikati import nadji_duplikate
from eva_dq.standardizacija import standardizuj_tabelu
from tests.pomocne import oglas, tabela


def test_tacan_duplikat():
    df = standardizuj_tabelu(tabela(
        oglas(id="A", created_at="2026-12-01 10:00"),
        oglas(id="B", created_at="2026-12-01 11:00"),
    ))
    d = nadji_duplikate(df)
    assert d.to_dict("records") == [{"id": "B", "original_id": "A", "tip": "TACAN", "slicnost": 100}]


def test_skoro_isti():
    # drugačiji zapis telefona i naslova, ali isti poslodavac, dan i posao
    df = standardizuj_tabelu(tabela(
        oglas(id="A"),
        oglas(id="B", title="HITNO: UTOVAR KAMIONA!!", employer_phone="+381601234567",
              created_at="2026-12-02 09:00"),
    ))
    d = nadji_duplikate(df)
    assert list(d["tip"]) == ["SKORO_ISTI"] and list(d["original_id"]) == ["A"]


def test_razliciti_oglasi_nisu_duplikati():
    df = standardizuj_tabelu(tabela(
        oglas(id="A"),
        oglas(id="B", title="Konobar za svadbu", description="Posluživanje gostiju na svadbi."),
        oglas(id="C", starts_at="21.12.2026 08:00"),   # isti posao, drugi dan
    ))
    assert nadji_duplikate(df).empty
