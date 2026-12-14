# Dokumentacija: Eva Data Quality

## 1. Koji problem rešava

Eva je platforma za jednokratne i povremene poslove. Oglasi stižu iz različitih izvora, pa je isti podatak zapisan na mnogo načina („Bgd”, „N.Beograd”, „Земун”), a javljaju se i greške (negativna satnica, neispravan telefon, prazna polja) i duplikati. Alat pre objave čisti i proverava oglase: svodi opštine i kategorije na šifarnik, standardizuje telefone, datume i iznose, nalazi duplikate, prijavljuje greške i predlaže kategoriju kada nedostaje.

## 2. Kako radi, korak po korak

`pokreni()` u `eva_dq/pokreni.py` redom: učitava CSV → standardizuje → traži duplikate → proverava pravila → predlaže kategorije → pravi uzorak za ručnu proveru → pokreće SQL provere → poredi sa ubačenim greškama → pravi izveštaj.

### Korak 1: standardizacija (`eva_dq/standardizacija.py`)

Osnova je **ključ** (`napravi_kljuc`): od bilo kog zapisa pravi se isti oblik (mala slova, ćirilica u latinicu, bez kvačica i interpunkcije). `"  N.Beograd "`, `"N. BEOGRAD"` i `"n beograd"` daju ključ `n beograd`. U rečniku `MAPA_OPSTINA` (ključ → prava vrednost) zatim se nalazi naziv koji se prikazuje sa kvačicama (`Novi Beograd`, `Voždovac`).

- `standardizuj_telefon`: zadržava cifre, uklanja `381` ili početnu nulu, proverava da je ostalo 8 ili 9 cifara i vraća `+381...`.
- `standardizuj_datum`: redom proba poznate formate datuma; prvi koji uspe pobeđuje.
- `standardizuj_iznos`: uklanja „din”, „RSD”, tačke i razmake i vraća ceo broj (novac je uvek ceo broj dinara).

Ove funkcije **ne bacaju grešku** kada ne razumeju vrednost, nego vraćaju `None`. Tako jedan loš red ne zaustavlja obradu, a provere posle prijavljuju problem. `standardizuj_tabelu` primenjuje sve to na celu tabelu i dodaje očišćene kolone pored sirovih.

### Korak 2: duplikati (`eva_dq/duplikati.py`)

- **Tačni duplikati** (`nadji_tacne`): isti sadržaj u svim kolonama osim id i vremena objave. Najstarija objava je original.
- **Skoro isti** (`nadji_skoro_iste`): isti oglas drugačije napisan („Utovar kamiona” i „HITNO UTOVAR KAMIONA!!”). Porede se samo oglasi sa **istim telefonom i istim danom početka** (*blocking*, da se ne poredi svaki sa svakim: 1.000 × 1.000 = milion parova). Unutar grupe biblioteka **rapidfuzz** meri sličnost teksta od 0 do 100. Ako su i naslov i opis bar 85, to je duplikat. Iz naslova se pre poređenja izbacuju reči kao „hitno”.

### Korak 3: provere (`eva_dq/provere.py`)

`proveri_oglas` ima jedno pravilo po tipu problema (16 tipova). Svaki problem ulazi u tabelu sa kolonama: id, tip, ozbiljnost (GREŠKA ili UPOZORENJE), kolona, vrednost, poruka. Granice (satnica 300 do 3.000 din, najviše 16 sati, najviše 100 radnika) su na vrhu fajla. `DATUM_PROVERE` je fiksiran na 13.12.2026. da bi testovi uvek davali isti rezultat. Pravila su opisana i u `PRAVILA_UNOSA.md`.

### Korak 4: predlog kategorije (`eva_dq/kategorije.py`)

`bodovi_po_kategoriji` za svaku kategoriju broji koliko njenih ključnih reči ima u naslovu i opisu. Ključna reč mora biti **početak** reči u tekstu: `kamion` pogađa `kamione`. (Ključna reč `let` pogađala je „letaka” i svrstavala deljenje letaka u aerodrom, pa je izbačena.) Pobeđuje kategorija sa najviše bodova; bez ijednog pogotka predlog je „ostalo”.

Ista funkcija služi i za upozorenje **„kategorija ne odgovara opisu”**: tekst ima bar 2 pogotka za drugu kategoriju, a nijedan za upisanu.

Ovo je klasifikator po ključnim rečima, ne jezički model (LLM). Mesto za LLM označeno je funkcijom `predlozi_kategoriju_llm`: modelu se šalju naslov, opis i lista dozvoljenih kategorija, a odgovor van liste ide na ručnu proveru.

### Korak 5: SQL provere (`sql/provere.sql`, `eva_dq/sql_provere.py`)

Podaci se učitavaju u SQLite bazu i ključne provere ponavljaju SQL upitima. Primer, iznos 0 ili negativan:

```sql
SELECT COUNT(*) FROM oglasi_sirovi
WHERE TRIM(pay_amount_rsd) <> ''
  AND CAST(REPLACE(... LOWER(pay_amount_rsd) ...) AS INTEGER) <= 0;
```

Python funkcija `napravi_kljuc` registrovana je u SQLite-u (`create_function`), pa SQL za opštine koristi isto pravilo kao Python. `uporedi_python_i_sql` stavlja brojeve jedan pored drugog.

### Korak 6: izveštaj (`eva_dq/izvestaj.py`)

Oglas je **spreman za objavu** ako nema nijednu GREŠKU i nije duplikat. Izveštaj čine CSV fajlovi i `izvestaj.html`: brojevi pre i posle čišćenja, greške po tipu, duplikati, tačnost predloga, poređenje Python i SQL provera i predlozi za šifarnik.

## 3. Šifarnik i baza

Šifarnik (`eva_dq/sifarnici.py`) je lista dozvoljenih vrednosti, kao tabele `municipalities` i `job_categories` u Evinoj bazi. Za svaku pravu vrednost (npr. `Novi Beograd`) postoji lista **alijasa**, tj. zapisa koje ljudi kucaju (`nbgd`, `n beograd`). Kategorije imaju i **ključne reči** (npr. za aerodrom: `prtljag`, `terminal`, `kofer`) za predlog kategorije.

SQLite baza služi za SQL provere i pravi se pri pokretanju. `sql/eva_sema_postgres.sql` je deo Evine šeme, samo kao dokumentacija; alat ne dira produkcijsku bazu.

## 4. Kako je provereno da radi

**Test podaci.** `eva_dq/generisi_podatke.py` pravi 950 oglasa iz šablona po kategoriji, zatim unosi neurednost (`Bgd`, `Земун`, `060 123 4567`), u oko 22% oglasa ubacuje jednu grešku (`data/ubacene_greske.csv`) i dodaje 50 duplikata, 22 tačna i 28 skoro istih (`data/ubaceni_duplikati.csv`). `random.seed(42)` daje uvek iste podatke. `eva_dq/procena.py` poredi poznate odgovore sa onim što je alat našao.

| Mera | Rezultat |
|---|---|
| Ubačene greške | nađeno 219 od 226 (97%), bez lažnih uzbuna |
| Duplikati | nađeno 50 od 50, bez lažnih |
| Python i SQL provere | slaže se 9 od 9 brojeva |
| Predlog kategorije, svih 1.000 oglasa | 94,1% |
| Predlog kategorije, uzorak od 50 oglasa | 50 od 50, u poređenju sa vrednostima iz generatora |
| Oglasa spremnih za objavu | 811 |

Svih 7 promašenih grešaka su „kategorija ne odgovara opisu” kod oglasa bez detalja, gde se vrsta posla ne može zaključiti iz teksta.

**Uzorak za ručnu proveru** je `data/uzorak_rucna_provera.csv`. Kada se za svih 50 oglasa popuni kolona `rucna_kategorija`, tačnost se meri prema ručnoj oceni umesto prema generatoru.

**Automatski testovi** (`tests/`, 61 test, `python -m pytest`): testovi pojedinačnih funkcija i `test_ceo_postupak.py`, koji pokreće ceo postupak na generisanim podacima i traži: svi duplikati nađeni, bar 95% grešaka nađeno, nula lažnih uzbuna, Python i SQL se slažu.

## 5. Ograničenja

- Podaci su izmišljeni. Greške i provere definisao je isti autor, pa brojevi pokazuju da pravila hvataju poznate tipove grešaka. Na pravim podacima pojaviće se i nepredviđene.
- Klasifikator po ključnim rečima ne može da svrsta oglas bez detalja.
- Šifarnik opština pokriva beogradske opštine i dva mesta iz okoline.
- Granice za iznos, trajanje i broj radnika su pretpostavke.
- Obrada uvek ide nad celim skupom. Za veliki broj oglasa provere bi trebalo izvršavati u bazi ili samo nad novim i izmenjenim oglasima.

## 6. Rečnik pojmova (pandas, Excel, SQL, Java)

| pandas / Python | Excel / SQL / Java |
|---|---|
| `DataFrame` (`df`) | jedan sheet u Excelu ili tabela u bazi |
| `df["opstina"]` | jedna kolona |
| `df["kolona"].apply(funkcija)` | formula povučena kroz celu kolonu |
| `df.groupby([...])` | `GROUP BY` |
| `df.duplicated()` / `df.merge()` | traženje istih redova / `JOIN` |
| rečnik `{"kljuc": vrednost}` | `HashMap` u Javi |
| `None` | `null` |
