# Pravila za unos oglasa na Evi

Ova pravila opisuju kako oglas treba da izgleda. Alat `eva_dq` proverava svako od njih; u zagradi je tip problema koji alat prijavljuje.

## Polja oglasa

| Polje | Pravilo | Primer dobro | Primer loše |
|---|---|---|---|
| Naslov | Obavezan. Vrsta posla jednostavnim rečima, normalnim slovima (ne SVE VELIKA), bez „HITNO” i bez više uzvičnika (za hitnost je predlog posebna oznaka, ne naslov). (`PRAZNO_OBAVEZNO_POLJE`) | Utovar kamiona | HITNO!!! UTOVAR KAMIONA!!! |
| Opis | Šta se radi, gde i koliko dugo. Bar jedna rečenica sa vrstom posla, da se oglas može svrstati. | Istovar šlepera sa građevinskim materijalom, rad sa paletama. | Sve info telefonom. |
| Kategorija | Obavezna, samo iz šifarnika. Mora odgovarati opisu. (`NEDOSTAJE_KATEGORIJA`, `NEPOZNATA_KATEGORIJA`, `KATEGORIJA_NE_ODGOVARA_OPISU`) | Aerodrom | catering, razno |
| Opština | Obavezna, samo iz šifarnika (opština, ne samo grad). (`NEPOZNATA_OPSTINA`, `SAMO_GRAD_BEZ_OPSTINE`) | Novi Beograd | Bgd, N.Beograd |
| Telefon | Obavezan, srpski broj. Čuva se u obliku `+381` + broj bez početne nule. (`NEISPRAVAN_TELEFON`) | +381601234567 | 12345 |
| Početak | Obavezan datum i vreme, posle trenutka objave i ne u prošlosti. (`NEISPRAVAN_DATUM`, `POCETAK_PRE_OBJAVE`, `DATUM_U_PROSLOSTI`) | 2026-12-20 08:00 | sutra ujutru |
| Trajanje | Broj sati, od 1 do 16. (`NEISPRAVNO_TRAJANJE`) | 8 | 0, 48 |
| Broj radnika | Ceo broj od 1 do 100. (`NEISPRAVAN_BROJ_RADNIKA`) | 3 | 0, 250 |
| Tip plaćanja | `HOURLY` (po satu) ili `FIXED` (za ceo posao). (`NEPOZNAT_TIP_PLACANJA`) | po satu | dogovor |
| Iznos | Ceo broj dinara, veći od 0. Satnica od 300 do 3.000 din; fiksni iznos od 1.000 do 300.000 din. (`NEGATIVAN_ILI_NULA_IZNOS`, `NEREALNA_SATNICA`, `NEREALAN_FIKSNI_IZNOS`) | 750 | -750, 7500 po satu |

Granice za iznos, trajanje i broj radnika su pretpostavke za ovu vrstu poslova i menjaju se na jednom mestu, na vrhu `eva_dq/provere.py`.

## Ozbiljnost

- **GREŠKA**: oglas se ne objavljuje dok se ne ispravi.
- **UPOZORENJE**: oglas može da prođe, ali ga treba pogledati ili ga alat dopunjava (npr. predlog kategorije).
- **Duplikat**: oglas se ne objavljuje; zadržava se starija objava.

## Pravila za šifarnike i nazive

1. Svaka vrednost u šifarniku ima jedan **pravi naziv** sa ispravnim slovima (š, ž, č, ć, đ): `Voždovac`, `Ketering i događaji`.
2. Kategorija ima i **slug**: mala slova, bez kvačica, reči spojene crticom: `utovar-istovar`.
3. Pogrešni ili skraćeni zapisi koje ljudi kucaju ne ulaze kao nove vrednosti, već kao **alijasi** postojeće vrednosti (`N.Beograd` → `Novi Beograd`). Velika/mala slova, kvačice i ćirilicu nije potrebno dodavati posebno; alat ih poredi preko ključa (`napravi_kljuc`).
4. Nova vrednost u šifarniku dodaje se tek kad se pojavi dovoljno oglasa za nju (izveštaj, deo 7 „Predlozi za šifarnik”), uz dogovor u timu.
5. Kategorija „Ostalo” ne bi trebalo da ima više od oko 10% oglasa. Ako raste, to je znak da nedostaje kategorija.

## Postupak kad alat prijavi problem

1. Pokrene se `python -m eva_dq.pokreni`.
2. Oglasi sa `spreman_za_objavu = True` u `izvestaj/oglasi_ocisceni.csv` mogu odmah.
3. Ostali se otvaraju u `izvestaj/problemi.csv` i ispravljaju (ili se javlja poslodavcu).
4. Predloženim kategorijama (`izvor_kategorije = AI predlog`) se proveri uzorak pre objave.
