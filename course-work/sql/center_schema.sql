-- Схема центра. Запуск: psql -v a_conn="host=... port=... dbname=... user=... password=..." -v b_conn="..." -f center_schema.sql
-- Центр хранит только обезличенную витрину profile_daily и реестр площадок; построчных запросов здесь нет.

\set ON_ERROR_STOP on

DROP SUBSCRIPTION IF EXISTS sub_site_a;
DROP SUBSCRIPTION IF EXISTS sub_site_b;
DROP VIEW IF EXISTS profile_freshness;
DROP TABLE IF EXISTS profile_daily, sites CASCADE;

-- Реестр площадок: какие узлы входят в контур и сколько времени данные считаются свежими.
CREATE TABLE sites (
    site_id         TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    stale_after_min INTEGER NOT NULL DEFAULT 15 CHECK (stale_after_min > 0)
);
INSERT INTO sites (site_id, title) VALUES ('site_a', 'Площадка A'), ('site_b', 'Площадка B');

-- Структура совпадает с площадкой; внешний ключ на реестр защищает от данных неизвестной площадки.
CREATE TABLE profile_daily (
    site_id           TEXT     NOT NULL REFERENCES sites (site_id),
    dev_ref           CHAR(64) NOT NULL,
    day               DATE     NOT NULL,
    model             TEXT     NOT NULL,
    requests          INTEGER  NOT NULL,
    completed         INTEGER  NOT NULL,
    failed            INTEGER  NOT NULL,
    pending           INTEGER  NOT NULL,
    prompt_tokens     BIGINT   NOT NULL,
    completion_tokens BIGINT   NOT NULL,
    avg_latency_ms    NUMERIC(12, 2) NOT NULL,
    built_at          TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (site_id, dev_ref, day, model)
);

-- Свежесть данных каждой площадки: по времени последней сборки витрины.
CREATE VIEW profile_freshness AS
SELECT s.site_id, s.title, MAX(p.built_at) AS last_built_at,
       now() - MAX(p.built_at) AS age,
       COALESCE(now() - MAX(p.built_at) > make_interval(mins => s.stale_after_min), TRUE) AS is_stale
FROM sites s
LEFT JOIN profile_daily p ON p.site_id = s.site_id
GROUP BY s.site_id, s.title, s.stale_after_min;

-- Подписки на публикации площадок; copy_data загружает уже существующие строки.
CREATE SUBSCRIPTION sub_site_a CONNECTION :'a_conn' PUBLICATION pub_profile
    WITH (copy_data = true, create_slot = true, slot_name = 'center_from_site_a');
CREATE SUBSCRIPTION sub_site_b CONNECTION :'b_conn' PUBLICATION pub_profile
    WITH (copy_data = true, create_slot = true, slot_name = 'center_from_site_b');

-- Роль аналитика: только чтение витрины и реестра.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'analyst_ro') THEN
        CREATE ROLE analyst_ro LOGIN PASSWORD 'analyst_ro_pass';
    END IF;
END
$$;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM analyst_ro;
GRANT SELECT ON profile_daily, sites, profile_freshness TO analyst_ro;
