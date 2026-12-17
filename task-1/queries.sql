-- Запросы задания 1. Параметры (направление, предмет, преподаватель) заданы примерами в условиях.
-- Нумерация совпадает с пунктами меню в client.py.

-- ============================================================================
-- Часть 1. Студенты
-- ============================================================================

-- 1.1 Списки групп по заданному направлению: ФИО и бюджет/внебюджет, по алфавиту.
SELECT g.name AS группа,
       s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') AS фио,
       CASE WHEN s.is_budget THEN 'бюджет' ELSE 'внебюджет' END AS форма_обучения
FROM students s
JOIN groups g   ON g.id = s.group_id
JOIN programs p ON p.id = g.program_id
WHERE p.name = 'Информатика и вычислительная техника'
ORDER BY g.name, s.last_name, s.first_name, s.middle_name;

-- 1.2 Студенты с фамилией на букву А (первая буква фамилии автора).
SELECT s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') AS фио,
       g.name AS группа,
       p.name AS направление
FROM students s
JOIN groups g   ON g.id = s.group_id
JOIN programs p ON p.id = g.program_id
WHERE s.last_name LIKE 'А%'
ORDER BY s.last_name, s.first_name;

-- 1.3 Список для поздравления по месяцам: Фамилия И.О., день и месяц рождения, группа, направление.
SELECT (ARRAY['январь','февраль','март','апрель','май','июнь','июль','август',
              'сентябрь','октябрь','ноябрь','декабрь'])[EXTRACT(MONTH FROM s.birth_date)::int] AS месяц,
       EXTRACT(DAY FROM s.birth_date)::int AS день,
       s.last_name || ' ' || LEFT(s.first_name, 1) || '.' || COALESCE(LEFT(s.middle_name, 1) || '.', '') AS студент,
       g.name AS группа,
       p.name AS направление
FROM students s
JOIN groups g   ON g.id = s.group_id
JOIN programs p ON p.id = g.program_id
ORDER BY EXTRACT(MONTH FROM s.birth_date), EXTRACT(DAY FROM s.birth_date), s.last_name;

-- 1.4 Студенты с возрастом в полных годах.
SELECT s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') AS фио,
       s.birth_date AS дата_рождения,
       EXTRACT(YEAR FROM AGE(CURRENT_DATE, s.birth_date))::int AS возраст
FROM students s
ORDER BY s.last_name, s.first_name;

-- 1.5 Студенты, у которых день рождения в текущем месяце.
SELECT s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') AS фио,
       s.birth_date AS дата_рождения,
       g.name AS группа
FROM students s
JOIN groups g ON g.id = s.group_id
WHERE EXTRACT(MONTH FROM s.birth_date) = EXTRACT(MONTH FROM CURRENT_DATE)
ORDER BY EXTRACT(DAY FROM s.birth_date), s.last_name;

-- 1.6 Количество студентов по каждому направлению.
SELECT p.name AS направление, COUNT(s.id) AS студентов
FROM programs p
LEFT JOIN groups g   ON g.program_id = p.id
LEFT JOIN students s ON s.group_id = g.id
GROUP BY p.id, p.name
ORDER BY p.name;

-- 1.7 Количество бюджетных и внебюджетных мест по группам с номером и названием направления.
SELECT g.name AS группа,
       p.code AS номер_направления,
       p.name AS направление,
       COUNT(*) FILTER (WHERE s.is_budget)     AS бюджет,
       COUNT(*) FILTER (WHERE NOT s.is_budget) AS внебюджет
FROM groups g
JOIN programs p ON p.id = g.program_id
LEFT JOIN students s ON s.group_id = g.id
GROUP BY g.id, g.name, p.code, p.name
ORDER BY g.name;

-- ============================================================================
-- Часть 2. Предметы, преподаватели, оценки
-- ============================================================================

-- 2.1 Списки групп по каждому предмету с указанием преподавателя.
SELECT sb.name AS предмет,
       t.last_name || ' ' || t.first_name || ' ' || COALESCE(t.middle_name, '') AS преподаватель,
       g.name AS группа
FROM program_subjects ps
JOIN subjects sb ON sb.id = ps.subject_id
JOIN teachers t  ON t.id = ps.teacher_id
JOIN groups g    ON g.program_id = ps.program_id
ORDER BY sb.name, g.name;

-- 2.2 Дисциплина, которую изучает максимальное число студентов (при равенстве выводятся все).
WITH cnt AS (
    SELECT sb.name AS предмет, COUNT(s.id) AS студентов
    FROM program_subjects ps
    JOIN subjects sb ON sb.id = ps.subject_id
    JOIN groups g    ON g.program_id = ps.program_id
    JOIN students s  ON s.group_id = g.id
    GROUP BY sb.id, sb.name
)
SELECT предмет, студентов
FROM cnt
WHERE студентов = (SELECT MAX(студентов) FROM cnt);

-- 2.3 Сколько студентов обучается у каждого преподавателя.
SELECT t.last_name || ' ' || t.first_name || ' ' || COALESCE(t.middle_name, '') AS преподаватель,
       COUNT(DISTINCT s.id) AS студентов
FROM teachers t
LEFT JOIN program_subjects ps ON ps.teacher_id = t.id
LEFT JOIN groups g            ON g.program_id = ps.program_id
LEFT JOIN students s          ON s.group_id = g.id
GROUP BY t.id, t.last_name, t.first_name, t.middle_name
ORDER BY студентов DESC, преподаватель;

-- 2.4 Доля сдавших по каждой дисциплине: отсутствие оценки и оценка 2 считаются несдачей.
SELECT sb.name AS предмет,
       COUNT(s.id) AS студентов,
       COUNT(*) FILTER (WHERE gr.grade >= 3) AS сдали,
       ROUND(100.0 * COUNT(*) FILTER (WHERE gr.grade >= 3) / COUNT(s.id), 1) AS доля_сдавших_процент
FROM program_subjects ps
JOIN subjects sb ON sb.id = ps.subject_id
JOIN groups g    ON g.program_id = ps.program_id
JOIN students s  ON s.group_id = g.id
LEFT JOIN grades gr ON gr.student_id = s.id AND gr.subject_id = ps.subject_id
GROUP BY sb.id, sb.name
ORDER BY sb.name;

-- 2.5 Средняя оценка по предметам среди сдавших.
SELECT sb.name AS предмет, ROUND(AVG(gr.grade), 2) AS средняя_оценка
FROM grades gr
JOIN subjects sb ON sb.id = gr.subject_id
WHERE gr.grade >= 3
GROUP BY sb.id, sb.name
ORDER BY sb.name;

-- 2.6 Группа с максимальной средней оценкой; отсутствующая оценка учитывается как 2.
WITH avg_by_group AS (
    SELECT g.name AS группа,
           ROUND(AVG(COALESCE(gr.grade, 2)), 3) AS средняя
    FROM groups g
    JOIN students s ON s.group_id = g.id
    JOIN program_subjects ps ON ps.program_id = g.program_id
    LEFT JOIN grades gr ON gr.student_id = s.id AND gr.subject_id = ps.subject_id
    GROUP BY g.id, g.name
)
SELECT группа, средняя
FROM avg_by_group
WHERE средняя = (SELECT MAX(средняя) FROM avg_by_group);

-- 2.7 Студенты, у которых все оценки отличные и нет несданных предметов.
SELECT s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') AS фио,
       g.name AS группа
FROM students s
JOIN groups g ON g.id = s.group_id
WHERE NOT EXISTS (
    SELECT 1
    FROM program_subjects ps
    LEFT JOIN grades gr ON gr.student_id = s.id AND gr.subject_id = ps.subject_id
    WHERE ps.program_id = g.program_id
      AND gr.grade IS DISTINCT FROM 5
)
ORDER BY g.name, s.last_name;

-- 2.8 Кандидаты на отчисление: не сдано не менее двух предметов.
SELECT s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') AS фио,
       g.name AS группа,
       COUNT(*) AS несдано
FROM students s
JOIN groups g ON g.id = s.group_id
JOIN program_subjects ps ON ps.program_id = g.program_id
LEFT JOIN grades gr ON gr.student_id = s.id AND gr.subject_id = ps.subject_id
WHERE gr.grade IS NULL OR gr.grade = 2
GROUP BY s.id, s.last_name, s.first_name, s.middle_name, g.name
HAVING COUNT(*) >= 2
ORDER BY несдано DESC, фио;

-- ============================================================================
-- Часть 3. Посещаемость
-- ============================================================================

-- 3.1 По заданному предмету: количество посещённых занятий (по каждому студенту).
SELECT s.last_name || ' ' || s.first_name AS студент,
       g.name AS группа,
       COUNT(*) AS посещено
FROM attendance a
JOIN lessons l  ON l.id = a.lesson_id
JOIN subjects sb ON sb.id = l.subject_id
JOIN students s ON s.id = a.student_id
JOIN groups g   ON g.id = s.group_id
WHERE sb.name = 'Математика' AND a.present
GROUP BY s.id, s.last_name, s.first_name, g.name
ORDER BY g.name, студент;

-- 3.2 По заданному предмету: количество пропущенных занятий (по каждому студенту).
SELECT s.last_name || ' ' || s.first_name AS студент,
       g.name AS группа,
       COUNT(*) AS пропущено
FROM attendance a
JOIN lessons l  ON l.id = a.lesson_id
JOIN subjects sb ON sb.id = l.subject_id
JOIN students s ON s.id = a.student_id
JOIN groups g   ON g.id = s.group_id
WHERE sb.name = 'Математика' AND NOT a.present
GROUP BY s.id, s.last_name, s.first_name, g.name
ORDER BY g.name, студент;

-- 3.3 По заданному преподавателю: количество студентов на каждом занятии.
SELECT l.lesson_date AS дата,
       ct.pair_number AS пара,
       sb.name AS предмет,
       g.name AS группа,
       COUNT(*) FILTER (WHERE a.present) AS присутствовало
FROM lessons l
JOIN teachers t      ON t.id = l.teacher_id
JOIN subjects sb     ON sb.id = l.subject_id
JOIN groups g        ON g.id = l.group_id
JOIN class_times ct  ON ct.id = l.class_time_id
LEFT JOIN attendance a ON a.lesson_id = l.id
WHERE t.last_name = 'Иванов'
GROUP BY l.id, l.lesson_date, ct.pair_number, sb.name, g.name
ORDER BY l.lesson_date, ct.pair_number;

-- 3.4 Для каждого студента общее время, потраченное на изучение каждого предмета (по посещённым парам).
SELECT s.last_name || ' ' || s.first_name AS студент,
       sb.name AS предмет,
       SUM(ct.end_time - ct.start_time) AS общее_время
FROM attendance a
JOIN lessons l      ON l.id = a.lesson_id
JOIN class_times ct ON ct.id = l.class_time_id
JOIN subjects sb    ON sb.id = l.subject_id
JOIN students s     ON s.id = a.student_id
WHERE a.present
GROUP BY s.id, s.last_name, s.first_name, sb.name
ORDER BY студент, предмет;
