-- EAV-схема для хранения индивидуальных дополнительных параметров студентов по группам.
-- Параметры разделены по типу данных: числовые и текстовые.

-- =============================================================================
-- Таблицы EAV-схемы
-- =============================================================================

-- Справочник допустимых параметров для каждой группы с указанием типа.
-- Тип ограничен двумя значениями: 'numeric' и 'text'.
CREATE TABLE IF NOT EXISTS group_param_def (
    id         SERIAL PRIMARY KEY,
    group_id   INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    param_name VARCHAR(100) NOT NULL,
    param_type VARCHAR(10)  NOT NULL CHECK (param_type IN ('numeric', 'text')),
    UNIQUE (group_id, param_name)
);

-- Числовые значения параметров студентов.
-- Привязан к определению параметра из group_param_def.
CREATE TABLE IF NOT EXISTS student_param_numeric (
    id         SERIAL PRIMARY KEY,
    student_id INTEGER      NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    param_id   INTEGER      NOT NULL REFERENCES group_param_def(id) ON DELETE CASCADE,
    value      NUMERIC      NOT NULL,
    UNIQUE (student_id, param_id)
);

-- Текстовые значения параметров студентов.
-- Привязан к определению параметра из group_param_def.
CREATE TABLE IF NOT EXISTS student_param_text (
    id         SERIAL PRIMARY KEY,
    student_id INTEGER      NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    param_id   INTEGER      NOT NULL REFERENCES group_param_def(id) ON DELETE CASCADE,
    value      TEXT         NOT NULL,
    UNIQUE (student_id, param_id)
);


-- =============================================================================
-- Вспомогательная процедура: добавить определение параметра для группы
-- =============================================================================

-- Регистрирует параметр заданного типа для группы, если он ещё не существует.
-- Возвращает id созданной или уже существующей записи.
CREATE OR REPLACE FUNCTION add_group_param(
    p_group_id   INTEGER,
    p_param_name VARCHAR,
    p_param_type VARCHAR
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_id INTEGER;
BEGIN
    INSERT INTO group_param_def (group_id, param_name, param_type)
    VALUES (p_group_id, p_param_name, p_param_type)
    ON CONFLICT (group_id, param_name) DO UPDATE SET param_type = EXCLUDED.param_type
    RETURNING id INTO v_id;

    RETURN v_id;
END;
$$;


-- =============================================================================
-- Функции для числовых параметров
-- =============================================================================

-- Вычисляет среднее значение числового параметра param_name для группы group_id.
-- Если значений нет, возвращает NULL.
CREATE OR REPLACE FUNCTION get_param_avg(
    p_group_id   INTEGER,
    p_param_name VARCHAR
)
RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_result NUMERIC;
BEGIN
    SELECT AVG(spn.value)
    INTO v_result
    FROM student_param_numeric spn
    JOIN group_param_def gpd ON gpd.id = spn.param_id
    WHERE gpd.group_id   = p_group_id
      AND gpd.param_name = p_param_name
      AND gpd.param_type = 'numeric';

    RETURN v_result;
END;
$$;

-- Вычисляет сумму числового параметра param_name для группы group_id.
-- Если значений нет, возвращает 0.
CREATE OR REPLACE FUNCTION get_param_sum(
    p_group_id   INTEGER,
    p_param_name VARCHAR
)
RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_result NUMERIC;
BEGIN
    SELECT COALESCE(SUM(spn.value), 0)
    INTO v_result
    FROM student_param_numeric spn
    JOIN group_param_def gpd ON gpd.id = spn.param_id
    WHERE gpd.group_id   = p_group_id
      AND gpd.param_name = p_param_name
      AND gpd.param_type = 'numeric';

    RETURN v_result;
END;
$$;


-- =============================================================================
-- Функция текстового поиска по параметрам
-- =============================================================================

-- Ищет подстроку search_term в текстовых параметрах студентов.
-- Если задан group_id — поиск ограничен группой; если задан student_id — одним студентом.
-- Возвращает таблицу: student_id, group_id, param_name, value.
CREATE OR REPLACE FUNCTION search_text_param(
    p_search_term VARCHAR,
    p_group_id    INTEGER DEFAULT NULL,
    p_student_id  INTEGER DEFAULT NULL
)
RETURNS TABLE (
    student_id INTEGER,
    group_id   INTEGER,
    param_name VARCHAR,
    value      TEXT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        s.id          AS student_id,
        s.group_id    AS group_id,
        gpd.param_name,
        spt.value
    FROM student_param_text spt
    JOIN group_param_def gpd ON gpd.id = spt.param_id
    JOIN students s ON s.id = spt.student_id
    WHERE spt.value ILIKE '%' || p_search_term || '%'
      AND (p_group_id   IS NULL OR s.group_id = p_group_id)
      AND (p_student_id IS NULL OR s.id       = p_student_id)
    ORDER BY s.group_id, s.id, gpd.param_name;
END;
$$;


-- =============================================================================
-- Демонстрационные данные EAV
-- =============================================================================

-- Пример регистрации параметров для первых двух групп.
-- Числовые параметры: среднее время в дороге (минуты), результат спортивного норматива.
-- Текстовые параметры: хобби, дополнительное образование.
DO $$
DECLARE
    v_g1 INTEGER;
    v_g2 INTEGER;
    v_p1 INTEGER; v_p2 INTEGER; v_p3 INTEGER; v_p4 INTEGER;
    v_s  INTEGER;
BEGIN
    -- Получаем две группы.
    SELECT id INTO v_g1 FROM groups ORDER BY id LIMIT 1;
    SELECT id INTO v_g2 FROM groups ORDER BY id OFFSET 1 LIMIT 1;

    IF v_g1 IS NULL OR v_g2 IS NULL THEN
        RAISE NOTICE 'Не найдено достаточно групп для демонстрационных данных EAV.';
        RETURN;
    END IF;

    -- Регистрируем числовые параметры.
    v_p1 := add_group_param(v_g1, 'commute_minutes', 'numeric');
    v_p2 := add_group_param(v_g1, 'sport_score',     'numeric');
    v_p3 := add_group_param(v_g2, 'commute_minutes', 'numeric');
    v_p4 := add_group_param(v_g2, 'sport_score',     'numeric');

    -- Регистрируем текстовые параметры.
    PERFORM add_group_param(v_g1, 'hobby',              'text');
    PERFORM add_group_param(v_g1, 'extra_education',    'text');
    PERFORM add_group_param(v_g2, 'hobby',              'text');
    PERFORM add_group_param(v_g2, 'extra_education',    'text');

    -- Заполняем числовые значения для студентов группы 1 (первые 5 студентов).
    FOR v_s IN SELECT id FROM students WHERE group_id = v_g1 ORDER BY id LIMIT 5
    LOOP
        INSERT INTO student_param_numeric (student_id, param_id, value)
        VALUES (v_s, v_p1, (20 + (v_s % 40))::NUMERIC)
        ON CONFLICT (student_id, param_id) DO NOTHING;

        INSERT INTO student_param_numeric (student_id, param_id, value)
        VALUES (v_s, v_p2, (60 + (v_s % 30))::NUMERIC)
        ON CONFLICT (student_id, param_id) DO NOTHING;
    END LOOP;

    -- Заполняем числовые значения для студентов группы 2 (первые 5 студентов).
    FOR v_s IN SELECT id FROM students WHERE group_id = v_g2 ORDER BY id LIMIT 5
    LOOP
        INSERT INTO student_param_numeric (student_id, param_id, value)
        VALUES (v_s, v_p3, (15 + (v_s % 50))::NUMERIC)
        ON CONFLICT (student_id, param_id) DO NOTHING;

        INSERT INTO student_param_numeric (student_id, param_id, value)
        VALUES (v_s, v_p4, (50 + (v_s % 40))::NUMERIC)
        ON CONFLICT (student_id, param_id) DO NOTHING;
    END LOOP;

    -- Заполняем текстовые значения для студентов группы 1 (первые 3 студента).
    DECLARE
        v_hobbies TEXT[] := ARRAY['шахматы', 'рисование', 'программирование'];
        v_edu     TEXT[] := ARRAY['музыкальная школа', 'курсы английского', 'нет'];
        v_i       INTEGER := 1;
        v_param_hobby_id INTEGER;
        v_param_edu_id   INTEGER;
    BEGIN
        SELECT id INTO v_param_hobby_id FROM group_param_def
        WHERE group_id = v_g1 AND param_name = 'hobby';

        SELECT id INTO v_param_edu_id FROM group_param_def
        WHERE group_id = v_g1 AND param_name = 'extra_education';

        FOR v_s IN SELECT id FROM students WHERE group_id = v_g1 ORDER BY id LIMIT 3
        LOOP
            INSERT INTO student_param_text (student_id, param_id, value)
            VALUES (v_s, v_param_hobby_id, v_hobbies[v_i])
            ON CONFLICT (student_id, param_id) DO NOTHING;

            INSERT INTO student_param_text (student_id, param_id, value)
            VALUES (v_s, v_param_edu_id, v_edu[v_i])
            ON CONFLICT (student_id, param_id) DO NOTHING;

            v_i := v_i + 1;
        END LOOP;
    END;

END;
$$;


-- =============================================================================
-- Поиск без указания студента: ассоциативный массив
-- =============================================================================

-- Возвращает jsonb-объект, где ключ - идентификатор студента, значение - найденное значение параметра.
-- Если у студента найдено несколько значений, они объединяются в массив.
CREATE OR REPLACE FUNCTION search_text_param_map(
    p_search_term VARCHAR,
    p_param_name  VARCHAR DEFAULT NULL,
    p_group_id    INTEGER DEFAULT NULL
)
RETURNS JSONB
LANGUAGE sql
STABLE
AS $$
    SELECT COALESCE(jsonb_object_agg(t.student_id::text, t.val), '{}'::jsonb)
    FROM (
        SELECT s.id AS student_id,
               CASE WHEN COUNT(*) = 1 THEN to_jsonb(MIN(spt.value))
                    ELSE to_jsonb(ARRAY_AGG(spt.value ORDER BY gpd.param_name)) END AS val
        FROM student_param_text spt
        JOIN group_param_def gpd ON gpd.id = spt.param_id
        JOIN students s ON s.id = spt.student_id
        WHERE spt.value ILIKE '%' || p_search_term || '%'
          AND (p_param_name IS NULL OR gpd.param_name = p_param_name)
          AND (p_group_id   IS NULL OR s.group_id = p_group_id)
        GROUP BY s.id
    ) t;
$$;
