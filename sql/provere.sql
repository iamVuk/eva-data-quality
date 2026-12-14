-- SQL verzija istih provera (SQLite).
-- Pokreće ih eva_dq/sql_provere.py i upoređuje rezultat sa Python (pandas) proverama.
-- Tabele:
--   oglasi_sirovi     - CSV tačno kako je stigao (sve kolone su tekst)
--   oglasi_ocisceni   - tabela posle standardizacije (datumi ISO, iznos ceo broj)
--   opstine_alijasi   - šifarnik: kljuc -> prava opština (svi poznati zapisi)
-- Funkcija kljuc(tekst) je ista Python funkcija napravi_kljuc, registrovana u SQLite-u.
-- Svaki upit počinje redom "-- naziv: ..." i vraća jedan broj.

-- naziv: tacni_duplikati
-- Koliko oglasa je višak: grupa od 3 ista oglasa = 2 duplikata.
SELECT COALESCE(SUM(broj - 1), 0)
FROM (
    SELECT COUNT(*) AS broj
    FROM oglasi_sirovi
    GROUP BY employer_name, employer_phone, title, description, category, municipality,
             starts_at, duration_hours, workers_needed, pay_type, pay_amount_rsd
    HAVING COUNT(*) > 1
);

-- naziv: prazan_naslov
SELECT COUNT(*) FROM oglasi_sirovi WHERE TRIM(title) = '';

-- naziv: prazan_telefon
SELECT COUNT(*) FROM oglasi_sirovi WHERE TRIM(employer_phone) = '';

-- naziv: prazna_kategorija
SELECT COUNT(*) FROM oglasi_sirovi WHERE TRIM(category) = '';

-- naziv: nepoznata_opstina
-- Opština koja se ne poklapa ni sa jednim poznatim zapisom iz šifarnika
-- (i nije samo 'Beograd'/'Bgd', to je posebno upozorenje).
SELECT COUNT(*)
FROM oglasi_sirovi o
LEFT JOIN opstine_alijasi a ON kljuc(o.municipality) = a.kljuc
WHERE a.kljuc IS NULL
  AND TRIM(o.municipality) <> ''
  AND kljuc(o.municipality) NOT IN ('beograd', 'bgd', 'bg', 'beograd grad');

-- naziv: negativan_ili_nula_iznos
-- Iznos iz sirovog teksta: skloni 'din', 'rsd', tačke i razmake, pa pretvori u broj.
SELECT COUNT(*)
FROM oglasi_sirovi
WHERE TRIM(pay_amount_rsd) <> ''
  AND CAST(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(LOWER(pay_amount_rsd),
          'din', ''), 'rsd', ''), '.', ''), ',', ''), ' ', '') AS INTEGER) <= 0;

-- naziv: datum_u_proslosti
SELECT COUNT(*) FROM oglasi_ocisceni WHERE pocetak < '2026-12-13';

-- naziv: pocetak_pre_objave
SELECT COUNT(*) FROM oglasi_ocisceni WHERE pocetak < kreiran;

-- naziv: nerealna_satnica
SELECT COUNT(*)
FROM oglasi_ocisceni
WHERE tip_placanja = 'HOURLY' AND iznos_rsd > 0 AND (iznos_rsd < 300 OR iznos_rsd > 3000);

-- naziv: kandidati_za_skoro_iste
-- "Blocking" u SQL-u: parovi oglasa sa istim telefonom i istim danom početka.
-- Sličnost teksta se posle meri u Pythonu (rapidfuzz).
SELECT COUNT(*)
FROM oglasi_ocisceni a
JOIN oglasi_ocisceni b
  ON a.telefon = b.telefon
 AND DATE(a.pocetak) = DATE(b.pocetak)
 AND a.id < b.id;
