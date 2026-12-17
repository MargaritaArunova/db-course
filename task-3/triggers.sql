-- Триггеры для контроля оценок и автоматического обновления агрегатных таблиц.
-- Вспомогательные таблицы создаются в этом же файле.

-- =============================================================================
-- Вспомогательные агрегатные таблицы
-- =============================================================================

-- Хранит среднюю оценку группы по каждому предмету отдельно.
CREATE TABLE IF NOT EXISTS group_subject_avg (
    group_id   INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    avg_grade  NUMERIC(5, 2),
    updated_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (group_id, subject_id),
    FOREIGN KEY (group_id)   REFERENCES groups(id)   ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

-- Хранит среднюю оценку группы по всем предметам суммарно.
CREATE TABLE IF NOT EXISTS group_avg (
    group_id   INTEGER PRIMARY KEY,
    avg_grade  NUMERIC(5, 2),
    updated_at TIMESTAMP DEFAULT NOW(),
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE
);

-- Хранит глобальную среднюю оценку по каждому предмету среди всех студентов.
CREATE TABLE IF NOT EXISTS subject_avg (
    subject_id INTEGER PRIMARY KEY,
    avg_grade  NUMERIC(5, 2),
    updated_at TIMESTAMP DEFAULT NOW(),
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

-- Поле teacher_id добавляется в grades для проверки права выставления оценки.
-- Если колонка уже существует, ALTER TABLE вернёт ошибку — игнорируем её через блок DO.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'grades' AND column_name = 'teacher_id'
    ) THEN
        ALTER TABLE grades ADD COLUMN teacher_id INTEGER REFERENCES teachers(id);
    END IF;
END;
$$;


-- =============================================================================
-- Триггерная функция 1: trg_validate_grade
-- =============================================================================

-- Проверяет, что выставляемая оценка принимает значение 2, 3, 4, 5 или NULL.
-- При нарушении выбрасывает исключение и отменяет операцию.
CREATE OR REPLACE FUNCTION trg_fn_validate_grade()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.grade IS NOT NULL AND NEW.grade NOT IN (2, 3, 4, 5) THEN
        RAISE EXCEPTION 'Недопустимая оценка: %. Допустимы значения 2, 3, 4, 5 или NULL.', NEW.grade;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validate_grade ON grades;
CREATE TRIGGER trg_validate_grade
    BEFORE INSERT OR UPDATE ON grades
    FOR EACH ROW
    EXECUTE FUNCTION trg_fn_validate_grade();


-- =============================================================================
-- Триггерная функция 2: trg_validate_grade_teacher
-- =============================================================================

-- Проверяет, что преподаватель (teacher_id в grades) назначен на данный предмет у данной группы.
-- Назначение определяется через таблицу program_subjects и группу студента.
CREATE OR REPLACE FUNCTION trg_fn_validate_grade_teacher()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_program_id INTEGER;
    v_assigned   BOOLEAN;
BEGIN
    -- Если teacher_id не задан, проверка пропускается.
    IF NEW.teacher_id IS NULL THEN
        RETURN NEW;
    END IF;

    -- Получаем направление группы студента.
    SELECT gr.program_id INTO v_program_id
    FROM students s
    JOIN groups gr ON gr.id = s.group_id
    WHERE s.id = NEW.student_id;

    -- Проверяем, есть ли у преподавателя назначение на предмет для этого направления.
    SELECT EXISTS (
        SELECT 1 FROM program_subjects
        WHERE program_id = v_program_id
          AND subject_id = NEW.subject_id
          AND teacher_id = NEW.teacher_id
    ) INTO v_assigned;

    IF NOT v_assigned THEN
        RAISE EXCEPTION
            'Преподаватель % не ведёт предмет % у направления %.', NEW.teacher_id, NEW.subject_id, v_program_id;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validate_grade_teacher ON grades;
CREATE TRIGGER trg_validate_grade_teacher
    BEFORE INSERT OR UPDATE ON grades
    FOR EACH ROW
    EXECUTE FUNCTION trg_fn_validate_grade_teacher();


-- =============================================================================
-- Триггерная функция 3: trg_update_avg_by_subject
-- =============================================================================

-- После вставки или обновления оценки пересчитывает среднее по предмету для группы.
-- Результат записывается в таблицу group_subject_avg (INSERT или UPDATE).
CREATE OR REPLACE FUNCTION trg_fn_update_avg_by_subject()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_group_id  INTEGER;
    v_new_avg   NUMERIC;
BEGIN
    -- Определяем группу студента.
    SELECT group_id INTO v_group_id FROM students WHERE id = NEW.student_id;

    -- Вычисляем новое среднее по предмету для этой группы.
    SELECT AVG(g.grade::NUMERIC)
    INTO v_new_avg
    FROM grades g
    JOIN students s ON s.id = g.student_id
    WHERE g.subject_id = NEW.subject_id
      AND s.group_id   = v_group_id
      AND g.grade IS NOT NULL;

    INSERT INTO group_subject_avg (group_id, subject_id, avg_grade, updated_at)
    VALUES (v_group_id, NEW.subject_id, v_new_avg, NOW())
    ON CONFLICT (group_id, subject_id)
    DO UPDATE SET avg_grade = EXCLUDED.avg_grade, updated_at = NOW();

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_update_avg_by_subject ON grades;
CREATE TRIGGER trg_update_avg_by_subject
    AFTER INSERT OR UPDATE ON grades
    FOR EACH ROW
    EXECUTE FUNCTION trg_fn_update_avg_by_subject();


-- =============================================================================
-- Триггерная функция 4: trg_update_avg_all_subjects
-- =============================================================================

-- После вставки или обновления оценки пересчитывает среднее по всем предметам группы.
-- Результат сохраняется в таблицу group_avg.
CREATE OR REPLACE FUNCTION trg_fn_update_avg_all_subjects()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_group_id INTEGER;
    v_new_avg  NUMERIC;
BEGIN
    SELECT group_id INTO v_group_id FROM students WHERE id = NEW.student_id;

    SELECT AVG(g.grade::NUMERIC)
    INTO v_new_avg
    FROM grades g
    JOIN students s ON s.id = g.student_id
    WHERE s.group_id = v_group_id
      AND g.grade IS NOT NULL;

    INSERT INTO group_avg (group_id, avg_grade, updated_at)
    VALUES (v_group_id, v_new_avg, NOW())
    ON CONFLICT (group_id)
    DO UPDATE SET avg_grade = EXCLUDED.avg_grade, updated_at = NOW();

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_update_avg_all_subjects ON grades;
CREATE TRIGGER trg_update_avg_all_subjects
    AFTER INSERT OR UPDATE ON grades
    FOR EACH ROW
    EXECUTE FUNCTION trg_fn_update_avg_all_subjects();


-- =============================================================================
-- Триггерная функция 5: trg_update_subject_avg
-- =============================================================================

-- После вставки или обновления оценки пересчитывает глобальное среднее по предмету.
-- Результат записывается в таблицу subject_avg.
CREATE OR REPLACE FUNCTION trg_fn_update_subject_avg()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_new_avg NUMERIC;
BEGIN
    SELECT AVG(grade::NUMERIC)
    INTO v_new_avg
    FROM grades
    WHERE subject_id = NEW.subject_id
      AND grade IS NOT NULL;

    INSERT INTO subject_avg (subject_id, avg_grade, updated_at)
    VALUES (NEW.subject_id, v_new_avg, NOW())
    ON CONFLICT (subject_id)
    DO UPDATE SET avg_grade = EXCLUDED.avg_grade, updated_at = NOW();

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_update_subject_avg ON grades;
CREATE TRIGGER trg_update_subject_avg
    AFTER INSERT OR UPDATE ON grades
    FOR EACH ROW
    EXECUTE FUNCTION trg_fn_update_subject_avg();
