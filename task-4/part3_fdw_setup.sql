-- Часть 3: подключение личных данных студентов с ВМ2 к ВМ1 через postgres_fdw.
-- Выполняется на ВМ1 в базе university после part2_prepare_vm1.sql (там остаётся student_enrollment).

CREATE EXTENSION IF NOT EXISTS postgres_fdw;

-- Параметры host, port и dbname заменить на адрес ВМ2; пароль задаётся в USER MAPPING.
CREATE SERVER vm2_personal
    FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host '192.168.1.20', port '5432', dbname 'university_personal',
             use_remote_estimate 'true', fetch_size '1000');

CREATE USER MAPPING FOR CURRENT_USER
    SERVER vm2_personal
    OPTIONS (user 'student_user', password 'student_pass');

CREATE SCHEMA IF NOT EXISTS personal_data;

-- Внешние таблицы повторяют структуру students и phones на ВМ2.
CREATE FOREIGN TABLE personal_data.students (
    id           INTEGER,
    last_name    VARCHAR(60),
    first_name   VARCHAR(60),
    middle_name  VARCHAR(60),
    birth_date   DATE,
    city         VARCHAR(80),
    street       VARCHAR(120),
    house_number VARCHAR(10),
    email        VARCHAR(120)
) SERVER vm2_personal OPTIONS (schema_name 'public', table_name 'students');

CREATE FOREIGN TABLE personal_data.phones (
    id         INTEGER,
    student_id INTEGER,
    phone      VARCHAR(20)
) SERVER vm2_personal OPTIONS (schema_name 'public', table_name 'phones');

-- Представление students собирает прежнюю таблицу из внешних личных данных и локального зачисления.
-- Благодаря этому запросы задания 1 выполняются без изменений.
CREATE VIEW public.students AS
SELECT p.id, p.last_name, p.first_name, p.middle_name, p.birth_date,
       p.city, p.street, p.house_number, p.email,
       e.group_id, e.is_budget
FROM personal_data.students p
JOIN public.student_enrollment e ON e.id = p.id;

CREATE VIEW public.phones AS
SELECT id, student_id, phone FROM personal_data.phones;
