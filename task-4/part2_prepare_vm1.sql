-- Подготовка ВМ1 (университетская система): удаляются личные данные студентов.
-- Выполняется в копии полной базы из задания 1.

BEGIN;

-- Телефоны относятся к личным данным и переезжают на ВМ2 целиком.
DROP TABLE phones;

-- Внешние ключи на students убираются: между разными серверами ссылочная целостность не поддерживается.
ALTER TABLE grades     DROP CONSTRAINT grades_student_id_fkey;
ALTER TABLE attendance DROP CONSTRAINT attendance_student_id_fkey;

-- В таблице остаются только учебные сведения: группа и форма обучения.
ALTER TABLE students
    DROP COLUMN last_name,
    DROP COLUMN first_name,
    DROP COLUMN middle_name,
    DROP COLUMN birth_date,
    DROP COLUMN city,
    DROP COLUMN street,
    DROP COLUMN house_number,
    DROP COLUMN email;

ALTER TABLE students RENAME TO student_enrollment;

COMMIT;
