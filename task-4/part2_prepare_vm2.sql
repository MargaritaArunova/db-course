-- Подготовка ВМ2 (личные данные): удаляется всё, кроме students и phones.
-- Выполняется в копии полной базы из задания 1.

BEGIN;

DROP TABLE attendance, lessons, class_times, grades, program_subjects, subjects, teachers;

-- Удаление столбца group_id вместе с ним убирает и внешний ключ на groups.
ALTER TABLE students
    DROP COLUMN group_id,
    DROP COLUMN is_budget;

DROP TABLE groups, programs;

COMMIT;
