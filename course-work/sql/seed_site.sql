-- Синтетические данные площадки. Запуск: psql -v site_id=site_a -f seed_site.sql
-- Токены вымышленные: хеш считается от строки вида seed-token-<login>, настоящих секретов здесь нет.

\set ON_ERROR_STOP on

BEGIN;

-- Начальные данные нарушают автомат состояний (запросы вставляются сразу завершёнными), поэтому триггер отключается только на время загрузки.
ALTER TABLE llm_requests DISABLE TRIGGER trg_request_status;

SELECT setseed(0.42);

INSERT INTO accounts (site_id, login, role, token_hash, created_at)
SELECT :'site_id', :'site_id' || '_' || l.name, l.role,
       encode(sha256(convert_to('seed-token-' || :'site_id' || '_' || l.name, 'UTF8')), 'hex'),
       '2026-10-15 09:00:00+00'
FROM (VALUES ('dev1', 'developer'), ('dev2', 'developer'), ('dev3', 'developer'),
             ('dev4', 'developer'), ('analyst1', 'analyst')) AS l (name, role);

-- По 70 запросов на разработчика за 2 ноября - 15 декабря: около 80% успешных и 20% отказов.
WITH gen AS (
    SELECT a.id AS account_id,
           (ARRAY['corp-llm-small', 'corp-llm-medium', 'corp-llm-large'])[1 + floor(random() * 3)::int] AS model,
           random() AS r_status,
           random() AS r_err,
           '2026-11-02 08:00:00+00'::timestamptz
               + (floor(random() * 43) || ' days')::interval
               + (floor(random() * 36000) || ' seconds')::interval AS created_at,
           floor(random() * 900 + 100)::int AS lat,
           floor(random() * 1500 + 50)::int AS pt,
           floor(random() * 1200 + 20)::int AS ct
    FROM accounts a, generate_series(1, 70)
    WHERE a.role = 'developer'
)
INSERT INTO llm_requests (account_id, model, status, prompt_tokens, completion_tokens, latency_ms, error_code, created_at)
SELECT account_id, model,
       CASE WHEN r_status < 0.8 THEN 'completed' ELSE 'failed' END,
       CASE WHEN r_status < 0.8 THEN pt END,
       CASE WHEN r_status < 0.8 THEN ct END,
       CASE WHEN r_status < 0.8 THEN lat ELSE lat * 4 END,
       CASE WHEN r_status >= 0.8 THEN
            (ARRAY['upstream_timeout', 'upstream_5xx', 'upstream_bad_response'])[1 + floor(r_err * 3)::int] END,
       created_at
FROM gen;

-- Два зависших запроса: процесс оборвался между созданием строки и получением ответа.
INSERT INTO llm_requests (account_id, model, status, latency_ms, created_at)
SELECT a.id, 'corp-llm-medium', 'pending', 0, '2026-12-10 11:30:00+00'
FROM accounts a WHERE a.login IN (:'site_id' || '_dev1', :'site_id' || '_dev3');

ALTER TABLE llm_requests ENABLE TRIGGER trg_request_status;

COMMIT;

SELECT build_profile('2026-11-01', '2026-12-31') AS profile_rows;
