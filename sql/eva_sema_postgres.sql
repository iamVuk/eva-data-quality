-- Deo šeme Evine baze (PostgreSQL) na koji se ovaj projekat oslanja.
-- Izvor: Evin tehnički plan, "Model baze (prva verzija)". Ovde samo kao dokumentacija;
-- projekat NE dira pravu bazu, već radi nad CSV fajlom i lokalnom SQLite bazom.

CREATE TABLE municipalities (          -- šifarnik opština
    id    UUID PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    city  TEXT NOT NULL
);

CREATE TABLE job_categories (          -- šifarnik vrsta posla
    id    UUID PRIMARY KEY,
    slug  TEXT NOT NULL UNIQUE,        -- npr. 'utovar-istovar'
    name  TEXT NOT NULL
);

CREATE TABLE job_posts (               -- oglasi
    id               UUID PRIMARY KEY,
    employer_id      UUID NOT NULL,
    category_id      UUID NOT NULL REFERENCES job_categories(id),
    title            TEXT NOT NULL,
    description      TEXT NOT NULL,
    municipality_id  UUID NOT NULL REFERENCES municipalities(id),
    address          TEXT,             -- privatno, vidi se tek posle prihvatanja
    starts_at        TIMESTAMPTZ NOT NULL,
    duration_hours   INTEGER,
    workers_needed   INTEGER NOT NULL,
    pay_type         TEXT NOT NULL CHECK (pay_type IN ('HOURLY', 'FIXED')),
    pay_amount_rsd   INTEGER NOT NULL, -- novac je uvek ceo broj dinara, nikad float
    status           TEXT NOT NULL,    -- OPEN, FILLED, CLOSED, CANCELLED, REMOVED_BY_ADMIN
    created_at       TIMESTAMPTZ NOT NULL,
    updated_at       TIMESTAMPTZ NOT NULL
);

-- Ideja: pravila iz ovog projekta mogu da postanu i ograničenja u bazi, npr.
-- ALTER TABLE job_posts ADD CHECK (pay_amount_rsd > 0);
-- ALTER TABLE job_posts ADD CHECK (workers_needed BETWEEN 1 AND 100);
