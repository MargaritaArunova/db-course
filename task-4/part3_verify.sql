-- Проверка части 3: запросы задания 1 выполняются на ВМ1 без изменений поверх представлений students и phones.
-- Запускать из каталога task-4: psql -d university -f part3_verify.sql

-- Данные действительно приходят с ВМ2: в плане запроса виден Foreign Scan.
EXPLAIN (VERBOSE, COSTS OFF)
SELECT last_name, first_name FROM personal_data.students WHERE last_name LIKE 'А%';

-- Число студентов и телефонов через представления.
SELECT (SELECT COUNT(*) FROM students) AS студентов, (SELECT COUNT(*) FROM phones) AS телефонов;

-- Все запросы задания 1 (файл содержит 19 запросов с комментариями).
\i ../task-1/queries.sql
