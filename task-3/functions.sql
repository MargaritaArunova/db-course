-- Хранимые функции для работы с оценками и посещаемостью студентов.
-- Все функции написаны на PL/pgSQL и опираются на схему БД из задания 1.

-- =============================================================================
-- 1. Средняя оценка по предмету для группы
-- =============================================================================

-- Функция возвращает среднюю оценку по предмету subject_id для группы group_id.
-- Если оценок нет, возвращает NULL.
CREATE OR REPLACE FUNCTION get_avg_grade_by_subject_group(
    p_subject_id INTEGER,
    p_group_id   INTEGER
)
RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_avg NUMERIC;
BEGIN
    SELECT AVG(g.grade::NUMERIC)
    INTO v_avg
    FROM grades g
    JOIN students s ON s.id = g.student_id
    WHERE g.subject_id = p_subject_id
      AND s.group_id   = p_group_id
      AND g.grade IS NOT NULL;

    RETURN v_avg;
END;
$$;


-- =============================================================================
-- 2. Средняя оценка по предмету для направления
-- =============================================================================

-- Функция возвращает среднюю оценку по предмету для всех студентов направления.
-- Студенты без оценки в расчёт не включаются.
CREATE OR REPLACE FUNCTION get_avg_grade_by_subject_program(
    p_subject_id  INTEGER,
    p_program_id  INTEGER
)
RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_avg NUMERIC;
BEGIN
    SELECT AVG(g.grade::NUMERIC)
    INTO v_avg
    FROM grades g
    JOIN students s ON s.id = g.student_id
    JOIN groups  gr ON gr.id = s.group_id
    WHERE g.subject_id  = p_subject_id
      AND gr.program_id = p_program_id
      AND g.grade IS NOT NULL;

    RETURN v_avg;
END;
$$;


-- =============================================================================
-- 3. Количество отличников в группе
-- =============================================================================

-- Отличник — студент, у которого все оценки равны 5 и нет предметов без оценки.
-- Отсутствие оценки по любому предмету направления считается неудовлетворительным.
CREATE OR REPLACE FUNCTION get_excellent_students_count(
    p_group_id INTEGER
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_count INTEGER;
BEGIN
    -- Отличник: все записи в grades для студента имеют grade = 5
    -- и нет предметов направления без записи в grades.
    SELECT COUNT(*)
    INTO v_count
    FROM students s
    WHERE s.group_id = p_group_id
      AND NOT EXISTS (
          -- Есть предмет для направления группы, по которому оценка не 5 или отсутствует
          SELECT 1
          FROM program_subjects ps
          JOIN groups gr ON gr.id = s.group_id AND gr.program_id = ps.program_id
          LEFT JOIN grades g ON g.student_id = s.id AND g.subject_id = ps.subject_id
          WHERE g.grade IS DISTINCT FROM 5
      );

    RETURN COALESCE(v_count, 0);
END;
$$;


-- =============================================================================
-- 4. Есть ли несданные экзамены у студента
-- =============================================================================

-- Возвращает TRUE, если у студента есть предмет с оценкой 2 или без оценки.
-- Проверяются все предметы направления, к которому принадлежит группа студента.
CREATE OR REPLACE FUNCTION has_failed_exams(
    p_student_id INTEGER
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
DECLARE
    v_has_failed BOOLEAN;
BEGIN
    SELECT EXISTS (
        SELECT 1
        FROM students s
        JOIN groups gr ON gr.id = s.group_id
        JOIN program_subjects ps ON ps.program_id = gr.program_id
        LEFT JOIN grades g ON g.student_id = s.id AND g.subject_id = ps.subject_id
        WHERE s.id = p_student_id
          AND (g.grade IS NULL OR g.grade = 2)
    )
    INTO v_has_failed;

    RETURN v_has_failed;
END;
$$;


-- =============================================================================
-- 5. Количество пропущенных занятий для студента
-- =============================================================================

-- Пропуск — запись в attendance с present = FALSE или отсутствие записи для занятия.
-- Считаются только занятия группы, в которой учится студент.
CREATE OR REPLACE FUNCTION get_missed_lessons_student(
    p_student_id INTEGER
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_missed INTEGER;
BEGIN
    SELECT COUNT(*)
    INTO v_missed
    FROM lessons l
    JOIN students s ON s.id = p_student_id AND s.group_id = l.group_id
    LEFT JOIN attendance a ON a.lesson_id = l.id AND a.student_id = p_student_id
    WHERE a.present IS DISTINCT FROM TRUE;

    RETURN COALESCE(v_missed, 0);
END;
$$;


-- =============================================================================
-- 6. Количество пропущенных занятий для группы
-- =============================================================================

-- Суммирует пропуски всех студентов группы по всем занятиям группы.
-- Отсутствие записи в attendance трактуется как пропуск.
CREATE OR REPLACE FUNCTION get_missed_lessons_group(
    p_group_id INTEGER
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_missed INTEGER;
BEGIN
    SELECT COUNT(*)
    INTO v_missed
    FROM lessons l
    JOIN students s ON s.group_id = l.group_id
    LEFT JOIN attendance a ON a.lesson_id = l.id AND a.student_id = s.id
    WHERE l.group_id = p_group_id
      AND a.present IS DISTINCT FROM TRUE;

    RETURN COALESCE(v_missed, 0);
END;
$$;


-- =============================================================================
-- 7. Количество пропущенных занятий для направления
-- =============================================================================

-- Суммирует пропуски всех студентов всех групп заданного направления.
-- Принцип подсчёта тот же: отсутствие записи = пропуск.
CREATE OR REPLACE FUNCTION get_missed_lessons_program(
    p_program_id INTEGER
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_missed INTEGER;
BEGIN
    SELECT COUNT(*)
    INTO v_missed
    FROM lessons l
    JOIN groups gr ON gr.id = l.group_id AND gr.program_id = p_program_id
    JOIN students s ON s.group_id = gr.id
    LEFT JOIN attendance a ON a.lesson_id = l.id AND a.student_id = s.id
    WHERE a.present IS DISTINCT FROM TRUE;

    RETURN COALESCE(v_missed, 0);
END;
$$;


-- =============================================================================
-- 8. Количество пропущенных занятий для преподавателя
-- =============================================================================

-- Считает суммарное количество студенческих пропусков на занятиях данного преподавателя.
-- Занятие берётся из таблицы lessons по полю teacher_id.
CREATE OR REPLACE FUNCTION get_missed_lessons_teacher(
    p_teacher_id INTEGER
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_missed INTEGER;
BEGIN
    SELECT COUNT(*)
    INTO v_missed
    FROM lessons l
    JOIN students s ON s.group_id = l.group_id
    LEFT JOIN attendance a ON a.lesson_id = l.id AND a.student_id = s.id
    WHERE l.teacher_id = p_teacher_id
      AND a.present IS DISTINCT FROM TRUE;

    RETURN COALESCE(v_missed, 0);
END;
$$;
