# Eva Data Quality

Izveštaj online: https://iamvuk.github.io/eva-data-quality/izvestaj/izvestaj.html

Mali Python alat koji **proverava i čisti oglase za poslove** pre nego što uđu u bazu platforme **Eva** (startap za jednokratne i povremene poslove u Beogradu: utovar, aerodrom, skela, konobarisanje, berba...).

Alat standardizuje podatke, pronalazi duplikate i greške, predlaže kategoriju kada nedostaje i pravi izveštaj. Iste ključne provere urađene su i u **SQL-u**, a rezultat je proveren **testovima** i poređenjem sa namerno ubačenim greškama.

## Problem

Oglasi stižu iz različitih izvora (Facebook grupe za poslove, Excel tabele firmi, ručni unos), pa je isti podatak zapisan na mnogo načina:

| Kolona | Primeri sirovih zapisa | Posle čišćenja |
|---|---|---|
| Opština | `Bgd`, `N.Beograd`, `NBGD`, `ZEMUN`, `Земун`, `vozdovac` | `Novi Beograd`, `Zemun`, `Voždovac` |
| Kategorija | `UTOVAR I ISTOVAR`, `utovar/istovar`, `catering` | `utovar-istovar`, `ketering` |
| Telefon | `060 123 4567`, `+381 60 1234567`, `060/1234567` | `+381601234567` |
| Datum | `20.12.2026.`, `20/12/2026 08:00`, `20.12.2026 8h` | `2026-12-20 08:00` |
| Iznos | `650 din`, `4.000 RSD` | `650`, `4000` (ceo broj dinara) |

Pored toga ima i pravih grešaka (negativna satnica, posao u prošlosti, telefon `12345`, prazna polja, pogrešna kategorija) i duplikata (ista firma isti oglas objavi dva puta, ponekad malo izmenjen).

## Pristup

```
oglasi_sirovi.csv
      │
      ▼
1. STANDARDIZACIJA   šifarnici opština i kategorija + alijasi, ćirilica→latinica,
      │              telefoni, datumi, iznosi            (eva_dq/standardizacija.py)
      ▼
2. DUPLIKATI         tačni (pandas) + skoro isti (rapidfuzz, isti telefon i dan)
      │                                                  (eva_dq/duplikati.py)
      ▼
3. PROVERE           16 pravila: GREŠKA ili UPOZORENJE   (eva_dq/provere.py)
      │
      ▼
4. PREDLOG KATEGORIJE klasifikator po ključnim rečima + uzorak od 50 za ručnu proveru
      │                                                  (eva_dq/kategorije.py)
      ▼
5. SQL PROVERE       iste provere u SQLite-u, brojevi se upoređuju sa Pythonom
      │                                                  (sql/provere.sql)
      ▼
6. IZVEŠTAJ          izvestaj/izvestaj.html + CSV fajlovi (eva_dq/izvestaj.py)
```

**Podaci.** Eva još nema dovoljno pravih oglasa, pa `eva_dq/generisi_podatke.py` pravi 1.000 realističnih oglasa sa namerno ubačenom neurednošću, greškama i duplikatima. Svaka ubačena greška se zapisuje u `data/ubacene_greske.csv`, pa znamo tačan odgovor i možemo da izmerimo koliko alat nalazi. Produkcijska baza se ne dira.

**Šema.** Kolone prate Evinu tabelu `job_posts` iz tehničkog plana (vidi `sql/eva_sema_postgres.sql`). Ulazni CSV je „sirovi uvoz” pre unosa u bazu: kategorija i opština su još slobodan tekst, a ne ID iz šifarnika.

**AI deo.** Za oglase bez kategorije alat predlaže kategoriju jednostavnim klasifikatorom po ključnim rečima (radi bez interneta i API ključa, i lako se objasni). Mesto gde bi išao LLM je označeno u `eva_dq/kategorije.py` (`predlozi_kategoriju_llm`). Bez obzira na metod, radi se ručna provera uzorka od 50 oglasa i meri se tačnost.

## Rezultati (na generisanim podacima)

| Šta | Rezultat |
|---|---|
| Oglasa | 1.000 (od toga 50 duplikata) |
| Različitih zapisa opštine | 92 → 19 |
| Različitih zapisa kategorije | 55 → 9 |
| Ubačenih grešaka pronađeno | **219 od 226** (97%), 0 lažnih uzbuna |
| Duplikata pronađeno | **50 od 50** (22 tačna, 28 skoro ista), 0 lažnih |
| Python i SQL provere | 9 od 9 brojeva se slaže |
| Predlog kategorije | 50/50 na uzorku; 94,1% na svih 1.000 oglasa |
| Spremno za objavu | 811 oglasa (bez grešaka i duplikata) |

Svih 7 promašenih grešaka su „kategorija ne odgovara opisu” kod oglasa bez detalja (npr. „Potreban radnik, sve info telefonom”), gde ni čovek ne može da zaključi vrstu posla. Sve provere po pravilima nalaze 100% ubačenih grešaka.

**Ograničenje:** greške i provere definisao je isti autor, pa ovi brojevi pokazuju da pravila hvataju *poznate* tipove grešaka. Na pravim podacima biće i grešaka koje nisu predviđene; zato postoji ručna provera uzorka i spisak „predloga za šifarnik” u izveštaju.

**Predlozi iz izveštaja:** 56% oglasa u kategoriji „Ostalo” su promocije i deljenje flajera, pa je predlog da to postane nova kategorija i filter. Oglasi iz Niša, Novog Sada, Kragujevca i Kraljeva su van šifarnika (Eva je za sada samo Beograd).

## Kako se pokreće

Potreban je Python 3.10 ili noviji.

```bash
pip install -r requirements.txt

python -m eva_dq.generisi_podatke   # (opciono) ponovo napravi test podatke
python -m eva_dq.pokreni            # pokreni ceo postupak i napravi izveštaj
python -m pytest                    # pokreni testove (61 test)
```

Na Windowsu umesto `python` može biti `py`. Izveštaj se otvara duplim klikom na `izvestaj/izvestaj.html`.

**Ručna provera uzorka:** otvori `data/uzorak_rucna_provera.csv` (radi i u Excelu), u kolonu `rucna_kategorija` upiši tačnu kategoriju za svih 50 oglasa (npr. `aerodrom`, `selidbe`), sačuvaj i ponovo pokreni `python -m eva_dq.pokreni`. Izveštaj će tada meriti tačnost prema ručnoj oceni umesto prema generatoru.

## Struktura

```
eva_dq/
  sifarnici.py         opštine, kategorije, alijasi, ključne reči
  standardizacija.py   čišćenje i svođenje na jednu vrednost
  duplikati.py         tačni i skoro isti duplikati
  provere.py           pravila kvaliteta (GREŠKA / UPOZORENJE)
  kategorije.py        predlog kategorije (mesto za LLM)
  sql_provere.py       pokreće sql/provere.sql u SQLite-u
  procena.py           poređenje sa ubačenim greškama
  izvestaj.py          CSV i HTML izveštaj
  pokreni.py           glavni program
  generisi_podatke.py  generator test podataka
sql/                   šema Eve (PostgreSQL) i SQL provere (SQLite)
tests/                 pytest testovi
data/                  sirovi podaci, tačni odgovori, uzorak za ručnu proveru
izvestaj/              rezultati: izvestaj.html, oglasi_ocisceni.csv, problemi.csv, duplikati.csv...
PRAVILA_UNOSA.md       pravila za unos i nazive
DOKUMENTACIJA.md       tehnička dokumentacija
```

## Šta alat pokriva

| Zadatak | Gde u projektu |
|---|---|
| Čišćenje, standardizacija i dopunjavanje podataka | `standardizacija.py`, AI predlog kategorije |
| Šifarnici (kategorije, mesta) | `sifarnici.py`, alijasi |
| Duplikati, greške, pogrešne kategorije, automatske provere | `duplikati.py`, `provere.py` |
| Predlozi boljih kategorija i filtera | izveštaj, deo 7 |
| Pravila za unos i dokumentacija | `PRAVILA_UNOSA.md`, ovaj README |
| Python, SQL i AI uz ručnu proveru uzorka | ceo projekat, `sql/provere.sql`, uzorak od 50 |
