-- Демонстрационные запросы для всех функций, триггеров и EAV из задания 3.
-- Перед выполнением убедитесь, что выполнены functions.sql, triggers.sql, eav.sql.

-- =============================================================================
-- РАЗДЕЛ 1: Демонстрация хранимых функций
-- =============================================================================

-- ---- 1.1 get_avg_grade_by_subject_group ----
-- Средняя оценка по первому предмету для первой группы.
SELECT
    s.id              AS subject_id,
    s.name            AS subject_name,
    gr.id             AS group_id,
    gr.name           AS group_name,
    get_avg_grade_by_subject_group(s.id, gr.id) AS avg_grade
FROM subjects s
CROSS JOIN groups gr
ORDER BY s.id, gr.id
LIMIT 10;

-- Вызов с конкретными параметрами (первый предмет и первая группа из БД).
SELECT get_avg_grade_by_subject_group(
    (SELECT id FROM subjects ORDER BY id LIMIT 1),
    (SELECT id FROM groups  ORDER BY id LIMIT 1)
) AS avg_grade_subject1_group1;


-- ---- 1.2 get_avg_grade_by_subject_program ----
-- Средняя оценка по каждому предмету для каждого направления.
SELECT
    s.id              AS subject_id,
    s.name            AS subject_name,
    p.id              AS program_id,
    p.name            AS program_name,
    get_avg_grade_by_subject_program(s.id, p.id) AS avg_grade
FROM subjects s
CROSS JOIN programs p
ORDER BY s.id, p.id
LIMIT 10;


-- ---- 1.3 get_excellent_students_count ----
-- Количество отличников в каждой группе.
SELECT
    gr.id   AS group_id,
    gr.name AS group_name,
    get_excellent_students_count(gr.id) AS excellent_count
FROM groups gr
ORDER BY gr.id;


-- ---- 1.4 has_failed_exams ----
-- Проверка наличия несданных экзаменов для каждого студента (первые 20).
SELECT
    s.id                                AS student_id,
    s.last_name || ' ' || s.first_name AS full_name,
    gr.name                             AS group_name,
    has_failed_exams(s.id)              AS has_failed
FROM students s
JOIN groups gr ON gr.id = s.group_id
ORDER BY s.id
LIMIT 20;

-- Только студенты с несданными экзаменами.
SELECT
    s.id                                AS student_id,
    s.last_name || ' ' || s.first_name AS full_name,
    gr.name                             AS group_name
FROM students s
JOIN groups gr ON gr.id = s.group_id
WHERE has_failed_exams(s.id) = TRUE
ORDER BY s.last_name, s.first_name
LIMIT 20;


-- ---- 1.5 get_missed_lessons_student ----
-- Количество пропущенных занятий для каждого студента (первые 20).
SELECT
    s.id                                AS student_id,
    s.last_name || ' ' || s.first_name AS full_name,
    gr.name                             AS group_name,
    get_missed_lessons_student(s.id)    AS missed_lessons
FROM students s
JOIN groups gr ON gr.id = s.group_id
ORDER BY missed_lessons DESC, s.last_name
LIMIT 20;


-- ---- 1.6 get_missed_lessons_group ----
-- Количество пропущенных занятий для каждой группы.
SELECT
    gr.id   AS group_id,
    gr.name AS group_name,
    p.name  AS program_name,
    get_missed_lessons_group(gr.id) AS missed_total
FROM groups gr
JOIN programs p ON p.id = gr.program_id
ORDER BY missed_total DESC;


-- ---- 1.7 get_missed_lessons_program ----
-- Количество пропущенных занятий для каждого направления.
SELECT
    p.id   AS program_id,
    p.name AS program_name,
    get_missed_lessons_program(p.id) AS missed_total
FROM programs p
ORDER BY missed_total DESC;


-- ---- 1.8 get_missed_lessons_teacher ----
-- Количество пропущенных занятий на занятиях каждого преподавателя.
SELECT
    t.id                                AS teacher_id,
    t.last_name || ' ' || t.first_name AS full_name,
    get_missed_lessons_teacher(t.id)    AS missed_total
FROM teachers t
ORDER BY missed_total DESC;


-- =============================================================================
-- РАЗДЕЛ 2: Демонстрация триггеров
-- =============================================================================

-- ---- 2.1 trg_validate_grade: корректные оценки ----
-- Вставляем допустимую оценку — должно пройти успешно.
-- Используем данные первого студента и предмета из его направления.
DO $$
DECLARE
    v_student_id INTEGER;
    v_subject_id INTEGER;
    v_group_id   INTEGER;
    v_program_id INTEGER;
BEGIN
    SELECT s.id, s.group_id, gr.program_id
    INTO v_student_id, v_group_id, v_program_id
    FROM students s
    JOIN groups gr ON gr.id = s.group_id
    ORDER BY s.id LIMIT 1;

    SELECT subject_id INTO v_subject_id
    FROM program_subjects
    WHERE program_id = v_program_id
    LIMIT 1;

    IF v_student_id IS NOT NULL AND v_subject_id IS NOT NULL THEN
        -- Попытка вставить корректную оценку.
        INSERT INTO grades (student_id, subject_id, grade)
        VALUES (v_student_id, v_subject_id, 5)
        ON CONFLICT (student_id, subject_id) DO UPDATE SET grade = 5;
        RAISE NOTICE 'Оценка 5 вставлена успешно для студента % предмет %.', v_student_id, v_subject_id;
    END IF;
END;
$$;

-- ---- 2.1 trg_validate_grade: недопустимая оценка ----
-- Следующий блок намеренно вызывает ошибку триггера.
-- В реальном приложении исключение перехватывается на уровне клиента.
DO $$
DECLARE
    v_student_id INTEGER;
    v_subject_id INTEGER;
    v_program_id INTEGER;
BEGIN
    SELECT s.id, gr.program_id
    INTO v_student_id, v_program_id
    FROM students s
    JOIN groups gr ON gr.id = s.group_id
    ORDER BY s.id LIMIT 1;

    SELECT subject_id INTO v_subject_id FROM program_subjects WHERE program_id = v_program_id LIMIT 1;

    BEGIN
        INSERT INTO grades (student_id, subject_id, grade)
        VALUES (v_student_id, v_subject_id, 6);
        RAISE NOTICE 'ОШИБКА: оценка 6 должна была быть отклонена!';
    EXCEPTION WHEN OTHERS THEN
        RAISE NOTICE 'Триггер trg_validate_grade сработал корректно: %', SQLERRM;
    END;
END;
$$;


-- ---- 2.2 trg_validate_grade_teacher: проверка преподавателя ----
-- Попытка вставить оценку от преподавателя, не ведущего этот предмет.
DO $$
DECLARE
    v_student_id  INTEGER;
    v_subject_id  INTEGER;
    v_program_id  INTEGER;
    v_teacher_id  INTEGER;
    v_bad_teacher INTEGER;
BEGIN
    SELECT s.id, gr.program_id
    INTO v_student_id, v_program_id
    FROM students s
    JOIN groups gr ON gr.id = s.group_id
    ORDER BY s.id LIMIT 1;

    SELECT subject_id, teacher_id INTO v_subject_id, v_teacher_id
    FROM program_subjects WHERE program_id = v_program_id LIMIT 1;

    -- Преподаватель, которого нет в назначениях этого предмета.
    SELECT id INTO v_bad_teacher FROM teachers
    WHERE id != v_teacher_id LIMIT 1;

    IF v_bad_teacher IS NOT NULL THEN
        BEGIN
            INSERT INTO grades (student_id, subject_id, grade, teacher_id)
            VALUES (v_student_id, v_subject_id, 4, v_bad_teacher)
            ON CONFLICT (student_id, subject_id) DO UPDATE SET grade = 4, teacher_id = v_bad_teacher;
            RAISE NOTICE 'ОШИБКА: должна была сработать проверка преподавателя!';
        EXCEPTION WHEN OTHERS THEN
            RAISE NOTICE 'Триггер trg_validate_grade_teacher сработал корректно: %', SQLERRM;
        END;
    ELSE
        RAISE NOTICE 'Невозможно проверить: в БД только один преподаватель.';
    END IF;
END;
$$;


-- ---- 2.3–2.5 Триггеры агрегации: проверка обновления таблиц ----
-- Вставляем оценку и сразу проверяем, что агрегатные таблицы обновились.
DO $$
DECLARE
    v_student_id INTEGER;
    v_subject_id INTEGER;
    v_group_id   INTEGER;
    v_program_id INTEGER;
BEGIN
    SELECT s.id, s.group_id, gr.program_id
    INTO v_student_id, v_group_id, v_program_id
    FROM students s
    JOIN groups gr ON gr.id = s.group_id
    ORDER BY s.id LIMIT 1;

    SELECT subject_id INTO v_subject_id
    FROM program_subjects WHERE program_id = v_program_id LIMIT 1;

    INSERT INTO grades (student_id, subject_id, grade)
    VALUES (v_student_id, v_subject_id, 4)
    ON CONFLICT (student_id, subject_id) DO UPDATE SET grade = 4;

    RAISE NOTICE 'Оценка вставлена. Проверяем агрегатные таблицы...';
END;
$$;

-- Просмотр содержимого агрегатных таблиц после триггерного обновления.
SELECT 'group_subject_avg' AS table_name, group_id, subject_id, avg_grade::TEXT, updated_at
FROM group_subject_avg
ORDER BY updated_at DESC
LIMIT 10;

SELECT 'group_avg' AS table_name, group_id, NULL::INTEGER AS subject_id, avg_grade::TEXT, updated_at
FROM group_avg
ORDER BY updated_at DESC
LIMIT 10;

SELECT 'subject_avg' AS table_name, NULL::INTEGER AS group_id, subject_id, avg_grade::TEXT, updated_at
FROM subject_avg
ORDER BY updated_at DESC
LIMIT 10;


-- =============================================================================
-- РАЗДЕЛ 3: Демонстрация EAV
-- =============================================================================

-- ---- 3.1 Просмотр зарегистрированных параметров ----
SELECT
    gpd.id,
    gr.name  AS group_name,
    gpd.param_name,
    gpd.param_type
FROM group_param_def gpd
JOIN groups gr ON gr.id = gpd.group_id
ORDER BY gr.id, gpd.param_name;


-- ---- 3.2 Числовые значения параметров студентов ----
SELECT
    s.last_name || ' ' || s.first_name AS student,
    gr.name     AS group_name,
    gpd.param_name,
    spn.value
FROM student_param_numeric spn
JOIN group_param_def gpd ON gpd.id = spn.param_id
JOIN students s ON s.id = spn.student_id
JOIN groups gr ON gr.id = s.group_id
ORDER BY gr.id, s.id, gpd.param_name;


-- ---- 3.3 get_param_avg: среднее числового параметра для первой группы ----
SELECT
    gr.name  AS group_name,
    'commute_minutes' AS param_name,
    get_param_avg(gr.id, 'commute_minutes') AS avg_value
FROM groups gr
ORDER BY gr.id
LIMIT 5;


-- ---- 3.4 get_param_sum: сумма числового параметра для первой группы ----
SELECT
    gr.name  AS group_name,
    'sport_score' AS param_name,
    get_param_sum(gr.id, 'sport_score') AS sum_value
FROM groups gr
ORDER BY gr.id
LIMIT 5;


-- ---- 3.5 search_text_param: поиск по текстовым параметрам ----
-- Поиск слова "школа" во всех группах.
SELECT * FROM search_text_param('школа');

-- Поиск "программирование" с ограничением по первой группе.
SELECT * FROM search_text_param(
    'программирование',
    p_group_id := (SELECT id FROM groups ORDER BY id LIMIT 1)
);

-- Поиск по конкретному студенту (первый студент из первой группы).
SELECT * FROM search_text_param(
    '',
    p_student_id := (SELECT id FROM students ORDER BY id LIMIT 1)
);

-- Поиск без ограничений — все текстовые параметры, содержащие 'е'.
SELECT
    stp.student_id,
    stp.group_id,
    stp.param_name,
    stp.value
FROM search_text_param('е') AS stp
ORDER BY stp.group_id, stp.student_id;


-- Поиск текстового параметра без указания студента: результат - ассоциативный массив (id студента -> значение).
SELECT search_text_param_map('е', 'hobby') AS найдено_по_хобби;
SELECT search_text_param_map('е', 'hobby', 1) AS найдено_в_группе_1;
