"""
IZVEŠTAJ: CSV fajlovi za dalju obradu + jedan HTML fajl koji se otvori u pregledaču.
"""
import html
from datetime import datetime

import pandas as pd

from eva_dq.provere import OPISI_TIPOVA
from eva_dq.sifarnici import KANDIDATI_ZA_NOVU_KATEGORIJU, KATEGORIJE
from eva_dq.standardizacija import napravi_kljuc

KOLONE_OCISCENE = ["id", "poslodavac", "telefon", "naslov", "opis", "kategorija_konacna",
                   "izvor_kategorije", "opstina", "grad", "pocetak", "trajanje_h", "broj_radnika",
                   "tip_placanja", "iznos_rsd", "kreiran", "je_duplikat", "broj_problema",
                   "spreman_za_objavu"]


def sazetak_po_tipu(problemi):
    """Broj problema po tipu, sa opisom i ozbiljnošću."""
    if problemi.empty:
        return pd.DataFrame(columns=["tip", "ozbiljnost", "broj", "opis"])
    t = problemi.groupby(["tip", "ozbiljnost"]).size().reset_index(name="broj")
    t["opis"] = t["tip"].map(OPISI_TIPOVA)
    return t.sort_values("broj", ascending=False)


def standardizacija_pre_posle(r):
    """Koliko različitih zapisa je bilo pre, a koliko posle standardizacije."""
    s, df = r["sirovi"], r["df"]
    redovi = [
        ("Opština", s["municipality"].nunique(), df["opstina"].nunique()),
        ("Kategorija", s["category"].nunique(), df["kategorija"].nunique()),
        ("Tip plaćanja", s["pay_type"].nunique(), df["tip_placanja"].nunique()),
        ("Format telefona (isti broj, drugi zapis)",
         s["employer_phone"].nunique(), df["telefon"].nunique()),
    ]
    return pd.DataFrame(redovi, columns=["kolona", "razlicitih_zapisa_pre", "razlicitih_posle"])


def predlozi_za_sifarnik(r):
    """Ideje za šifarnik: nepoznate opštine i grupe oglasa u 'Ostalo' koje bi mogle biti nova kategorija."""
    df, problemi = r["df"], r["problemi"]
    redovi = []
    nepoznate = problemi[problemi["tip"] == "NEPOZNATA_OPSTINA"]["vrednost"].value_counts()
    for vrednost, broj in nepoznate.items():
        redovi.append(("Opština van šifarnika", vrednost, broj,
                       "Odluka: proširiti Evu na to mesto ili odbiti oglas"))
    ostalo = df[df["kategorija_konacna"] == "ostalo"]
    for naziv, reci in KANDIDATI_ZA_NOVU_KATEGORIJU.items():
        broj = sum(any(r_ in napravi_kljuc(f"{n} {o}") for r_ in reci)
                   for n, o in zip(ostalo["naslov"], ostalo["opis"]))
        if broj:
            udeo = round(100 * broj / max(len(ostalo), 1))
            redovi.append(("Nova kategorija", naziv, broj,
                           f"{udeo}% oglasa iz 'Ostalo' - predlog: dodati kategoriju i filter"))
    return pd.DataFrame(redovi, columns=["vrsta", "vrednost", "broj_oglasa", "predlog"])


def sacuvaj_csv(r, folder):
    ocisceni = r["df"][KOLONE_OCISCENE].copy()
    ocisceni["iznos_rsd"] = ocisceni["iznos_rsd"].astype("Int64")
    ocisceni.to_csv(folder / "oglasi_ocisceni.csv", index=False, encoding="utf-8")
    r["problemi"].to_csv(folder / "problemi.csv", index=False, encoding="utf-8")
    r["duplikati"].to_csv(folder / "duplikati.csv", index=False, encoding="utf-8")
    sazetak_po_tipu(r["problemi"]).to_csv(folder / "sazetak_po_tipu.csv", index=False, encoding="utf-8")
    r["poredjenje"].to_csv(folder / "python_vs_sql.csv", index=False, encoding="utf-8")
    if "procena_greske" in r:
        r["procena_greske"].to_csv(folder / "procena_greske.csv", index=False, encoding="utf-8")


def _tabela(df):
    return df.to_html(index=False, classes="tabela", border=0, escape=True)


def sacuvaj_html(r, putanja):
    df, problemi, duplikati, u = r["df"], r["problemi"], r["duplikati"], r["uzorak"]
    ukupno = len(df)
    spremni = int(df["spreman_za_objavu"].sum())
    sa_greskom = problemi[problemi["ozbiljnost"] == "GREŠKA"]["id"].nunique()
    kartice = [
        ("Oglasa ukupno", ukupno),
        ("Duplikata", len(duplikati)),
        ("Oglasa sa greškom", sa_greskom),
        ("Spremno za objavu", f"{spremni} ({round(100 * spremni / ukupno)}%)"),
        ("Tačnost AI predloga (uzorak)", f"{u['pogodjeno']}/{u['ukupno']} = {int(u['tacnost'] * 100)}%"),
    ]
    kategorije = (df["kategorija_konacna"].map(lambda s: KATEGORIJE[s]["naziv"])
                  .value_counts().rename_axis("kategorija").reset_index(name="broj_oglasa"))
    primeri = problemi.merge(df[["id", "naslov"]], on="id").head(15)[
        ["id", "naslov", "tip", "kolona", "vrednost"]]
    dup_primeri = duplikati.merge(df[["id", "naslov"]], on="id").merge(
        df[["id", "naslov"]].rename(columns={"id": "original_id", "naslov": "naslov_originala"}),
        on="original_id")
    dup_primeri = dup_primeri[dup_primeri["tip"] == "SKORO_ISTI"].head(8)[
        ["id", "naslov", "original_id", "naslov_originala", "slicnost"]]
    sve_slaze = bool(r["poredjenje"]["slaze_se"].all())

    delovi = [f"""<!DOCTYPE html><html lang="sr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Eva Data Quality - izveštaj</title>
<style>
 body {{ font-family: system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
        max-width: 1050px; margin: 40px auto; padding: 0 20px; color: #1a1a1a; line-height: 1.5; }}
 h1 {{ font-size: 30px; margin-bottom: 4px; }} h1 span {{ color: #f26b1d; }}
 h2 {{ margin-top: 42px; border-bottom: 2px solid #f26b1d; padding-bottom: 6px; font-size: 21px; }}
 .podnaslov {{ color: #666; margin-top: 0; }}
 .kartice {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin: 26px 0; }}
 .kartica {{ background: #111; color: #fff; border-radius: 12px; padding: 16px 18px; }}
 .kartica b {{ display: block; font-size: 25px; color: #f26b1d; }}
 .tabela {{ border-collapse: collapse; width: 100%; font-size: 14px; margin: 10px 0; }}
 .tabela th {{ background: #f4f4f4; text-align: left; padding: 8px; }}
 .tabela td {{ border-top: 1px solid #e5e5e5; padding: 7px 8px; vertical-align: top; }}
 .ok {{ color: #1d7f3a; font-weight: 600; }} .napomena {{ color: #555; font-size: 14px; }}
</style></head><body>
<h1><span>EVA</span> Data Quality</h1>
<p class="podnaslov">Provera i čišćenje oglasa za poslove · napravljeno {datetime.now():%d.%m.%Y. %H:%M}</p>
<div class="kartice">""" + "".join(f'<div class="kartica"><b>{html.escape(str(v))}</b>{html.escape(k)}</div>'
                                    for k, v in kartice) + "</div>",
        "<h2>1. Standardizacija: pre i posle</h2>",
        "<p>Isti podatak je bio zapisan na mnogo načina ('Bgd', 'N.Beograd', 'Земун', '060 123 4567'). "
        "Posle čišćenja svaka vrednost je iz šifarnika.</p>",
        _tabela(standardizacija_pre_posle(r)),
        "<h2>2. Greške i upozorenja po tipu</h2>", _tabela(sazetak_po_tipu(problemi)),
        "<p class='napomena'>Primeri (prvih 15, ceo spisak je u problemi.csv):</p>", _tabela(primeri),
        "<h2>3. Duplikati</h2>",
        f"<p>Tačnih duplikata: <b>{int((duplikati['tip'] == 'TACAN').sum())}</b>, "
        f"skoro istih: <b>{int((duplikati['tip'] == 'SKORO_ISTI').sum())}</b>. "
        "Skoro isti = isti telefon i dan početka, sličnost naslova i opisa bar 85/100.</p>",
        _tabela(dup_primeri),
        "<h2>4. AI predlog kategorije</h2>",
        f"<p>Oglasa bez kategorije: <b>{int((df['izvor_kategorije'] == 'AI predlog').sum())}</b>, svima je predložena kategorija. "
        f"Ručna provera uzorka od {u['ukupno']} oglasa: <b>{u['pogodjeno']} tačno ({int(u['tacnost'] * 100)}%)</b>. "
        f"<span class='napomena'>Upoređeno sa: {html.escape(u['izvor'])}.</span></p>",
    ]
    if len(u["promasaji"]):
        delovi.append("<p class='napomena'>Promašaji u uzorku:</p>" +
                      _tabela(u["promasaji"][["id", "naslov", "predlog_alata", "tacna"]]))
    if "tacnost_svi" in r:
        delovi.append(f"<p>Na svih {ukupno} oglasa (predlog samo iz naslova i opisa, upoređen sa pravom kategorijom) "
                      f"tačnost je <b>{round(r['tacnost_svi'] * 100, 1)}%</b>. Promašaji su uglavnom oglasi bez detalja "
                      "(npr. 'Potreban radnik, sve info telefonom'), koje ni čovek ne može da svrsta bez poziva.</p>")
    delovi += [
        "<p>Raspodela kategorija posle čišćenja:</p>", _tabela(kategorije),
        "<h2>5. Unakrsna provera: Python i SQL</h2>",
        "<p>Iste provere urađene i SQL upitima nad SQLite bazom (sql/provere.sql). "
        + ("<span class='ok'>Svi brojevi se slažu.</span>" if sve_slaze else "<b>Neki brojevi se ne slažu!</b>") + "</p>",
        _tabela(r["poredjenje"]),
    ]
    if "procena_greske" in r:
        pg, pd_ = r["procena_greske"], r["procena_duplikati"]
        delovi += [
            "<h2>6. Da li alat radi? Poređenje sa ubačenim greškama</h2>",
            f"<p>U test podatke smo namerno ubacili <b>{pg['ubaceno'].sum()}</b> grešaka i "
            f"<b>{pd_['ubaceno'].sum()}</b> duplikata. Alat je našao <b>{pg['pronadjeno_tacno'].sum()}</b> grešaka "
            f"i <b>{pd_['pronadjeno_tacno'].sum()}</b> duplikata, uz <b>{pg['lazne_uzbune'].sum() + pd_['lazne_uzbune'].sum()}</b> lažnih uzbuna.</p>",
            _tabela(pg), _tabela(pd_),
            "<p class='napomena'>Ovo pokazuje da pravila hvataju poznate tipove grešaka. Na pravim podacima biće i grešaka "
            "koje nismo predvideli, zato ostaje ručna provera uzorka.</p>",
        ]
    delovi += ["<h2>7. Predlozi za šifarnik i kategorije</h2>", _tabela(predlozi_za_sifarnik(r)),
               "</body></html>"]
    putanja.write_text("\n".join(delovi), encoding="utf-8")


def ispisi_sazetak(r):
    df, problemi, duplikati, u = r["df"], r["problemi"], r["duplikati"], r["uzorak"]
    print(f"Oglasa: {len(df)} | duplikata: {len(duplikati)} | problema: {len(problemi)} | "
          f"spremno za objavu: {int(df['spreman_za_objavu'].sum())}")
    print(f"Tačnost AI predloga na uzorku: {u['pogodjeno']}/{u['ukupno']} ({u['izvor']})")
    print("Python i SQL se slažu:", bool(r["poredjenje"]["slaze_se"].all()))
    print("Izveštaj: izvestaj/izvestaj.html")
