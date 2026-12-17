# Задание 3. Хранимые функции, триггеры и EAV

## 1. Хранимые функции

Все функции написаны на PL/pgSQL и опираются на схему БД из задания 1.

### 1.1 get_avg_grade_by_subject_group(subject_id, group_id) -> numeric

Вычисляет среднюю оценку по предмету для студентов указанной группы. Студенты без оценки (grade IS NULL) в расчёт не включаются.

Пример вызова:
```sql
SELECT get_avg_grade_by_subject_group(1, 2);
-- Результат: 3.76
```

### 1.2 get_avg_grade_by_subject_program(subject_id, program_id) -> numeric

Вычисляет среднюю оценку по предмету для всех студентов заданного направления, объединяя данные по всем группам этого направления.

Пример вызова:
```sql
SELECT get_avg_grade_by_subject_program(1, 1);
-- Результат: 3.81
```

### 1.3 get_excellent_students_count(group_id) -> integer

Возвращает количество отличников в группе. Отличником считается студент, у которого все оценки по предметам направления равны 5. Отсутствие оценки по любому предмету трактуется как неудовлетворительно.

Пример вызова:
```sql
SELECT get_excellent_students_count(1);
-- Результат: 3
```

### 1.4 has_failed_exams(student_id) -> boolean

Возвращает TRUE, если у студента есть предмет с оценкой 2 или без оценки. Проверяются все предметы направления, к которому принадлежит группа студента.

Пример вызова:
```sql
SELECT has_failed_exams(5);
-- Результат: true
```

### 1.5 get_missed_lessons_student(student_id) -> integer

Считает количество занятий, которые студент пропустил. Пропуском считается запись attendance.present = FALSE или отсутствие записи в таблице attendance для занятия группы.

Пример вызова:
```sql
SELECT get_missed_lessons_student(10);
-- Результат: 19
```

### 1.6 get_missed_lessons_group(group_id) -> integer

Возвращает суммарное количество пропусков по всем студентам и всем занятиям группы.

Пример вызова:
```sql
SELECT get_missed_lessons_group(1);
-- Результат: 110
```

### 1.7 get_missed_lessons_program(program_id) -> integer

Суммирует пропуски всех студентов всех групп заданного направления.

Пример вызова:
```sql
SELECT get_missed_lessons_program(1);
-- Результат: 110
```

### 1.8 get_missed_lessons_teacher(teacher_id) -> integer

Считает суммарное количество студенческих пропусков на занятиях конкретного преподавателя (по полю lessons.teacher_id).

Пример вызова:
```sql
SELECT get_missed_lessons_teacher(3);
-- Результат: 55
```

---

## 2. Триггеры

### 2.1 trg_validate_grade

Тип: BEFORE INSERT OR UPDATE на таблице grades.
Функция: trg_fn_validate_grade.

Проверяет, что значение поля grade принадлежит множеству {2, 3, 4, 5} или равно NULL. При нарушении выбрасывает исключение и отменяет операцию.

Пример срабатывания:
```sql
INSERT INTO grades (student_id, subject_id, grade, teacher_id) VALUES (15, 1, 7, 1);
-- ERROR: Недопустимая оценка: 7. Допустимы значения 2, 3, 4, 5 или NULL.
```

### 2.2 trg_validate_grade_teacher

Тип: BEFORE INSERT OR UPDATE на таблице grades.
Функция: trg_fn_validate_grade_teacher.

Проверяет, что преподаватель (grades.teacher_id) действительно назначен на данный предмет для направления группы студента через таблицу program_subjects. Для хранения идентификатора преподавателя в таблицу grades добавлена колонка teacher_id.

Пример срабатывания:
```sql
INSERT INTO grades (student_id, subject_id, grade, teacher_id) VALUES (15, 1, 5, 2);
-- ERROR: Преподаватель 2 не ведёт предмет 1 у направления 1.
```

### 2.3 trg_update_avg_by_subject

Тип: AFTER INSERT OR UPDATE на таблице grades.
Функция: trg_fn_update_avg_by_subject.

После каждого изменения оценки пересчитывает среднее по данному предмету для группы студента и сохраняет результат в таблицу group_subject_avg (обновление по ключу (group_id, subject_id)).

Пример: студенту 15 (группа 1) выставлена оценка 5 по предмету 1 (преподаватель 1). Таблица group_subject_avg после вставки:
```
group_id | subject_id | avg_grade
---------+------------+----------
       1 |          1 |      3.93
```

### 2.4 trg_update_avg_all_subjects

Тип: AFTER INSERT OR UPDATE на таблице grades.
Функция: trg_fn_update_avg_all_subjects.

После каждого изменения оценки пересчитывает общую среднюю оценку группы по всем предметам и сохраняет в таблицу group_avg (ключ: group_id).

Таблица group_avg после той же вставки:
```
group_id | avg_grade
---------+----------
       1 |      3.92
```

### 2.5 trg_update_subject_avg

Тип: AFTER INSERT OR UPDATE на таблице grades.
Функция: trg_fn_update_subject_avg.

После каждого изменения оценки пересчитывает глобальное среднее по предмету среди всех студентов всех групп и сохраняет в таблицу subject_avg (ключ: subject_id).

Таблица subject_avg после той же вставки:
```
subject_id | avg_grade
-----------+----------
         1 |      3.71
```

Тригеры срабатывают только на изменения после своего создания, поэтому таблицы агрегатов заполняются по мере выставления новых оценок. Значения 3.93, 3.92 и 3.71 сверены с прямым подсчётом `AVG` по таблице grades. После изменения оценки того же студента на 3 среднее группы по предмету пересчиталось до 3.80.

---

## 3. EAV (Entity-Attribute-Value)

### 3.1 Структура таблиц

Механизм реализован через три таблицы:

group_param_def — справочник параметров группы:
- id, group_id, param_name, param_type ('numeric' | 'text')
- уникальный ключ (group_id, param_name)

student_param_numeric — числовые значения параметров:
- id, student_id, param_id, value (NUMERIC)
- уникальный ключ (student_id, param_id)

student_param_text — текстовые значения параметров:
- id, student_id, param_id, value (TEXT)
- уникальный ключ (student_id, param_id)

Каждая группа может иметь свой индивидуальный набор параметров. Набор регистрируется через функцию add_group_param(group_id, param_name, param_type).

Пример параметров:
- Для группы ИВТ-101: commute_minutes (numeric), sport_score (numeric), hobby (text), extra_education (text)
- Для группы ИВТ-102 набор такой же в демонстрационных данных, но функция add_group_param позволяет задать любой другой набор отдельно для каждой группы

### 3.2 Функции для числовых параметров

get_param_avg(group_id, param_name) -> numeric

Возвращает среднее значение числового параметра по студентам группы.

```sql
SELECT get_param_avg(1, 'commute_minutes');
-- Результат: 23.00
```

get_param_sum(group_id, param_name) -> numeric

Возвращает суммарное значение числового параметра по студентам группы.

```sql
SELECT get_param_sum(1, 'sport_score');
-- Результат: 315.00
```

### 3.3 Функция текстового поиска

search_text_param(search_term, group_id DEFAULT NULL, student_id DEFAULT NULL)

Возвращает TABLE(student_id, group_id, param_name, value).

Выполняет поиск подстроки (без учёта регистра) по всем текстовым параметрам. Параметры group_id и student_id необязательны: без них поиск выполняется по всей БД. Каждая строка результата содержит идентификатор студента, идентификатор группы, имя параметра и найденное значение, то есть указано, в каком параметре, в какой группе и у какого студента найдено значение.

```sql
SELECT * FROM search_text_param('школа');
-- student_id | group_id | param_name      | value
--          1 |        1 | extra_education | музыкальная школа

SELECT * FROM search_text_param('программирование', p_group_id := 1);
-- student_id | group_id | param_name | value
--          3 |        1 | hobby      | программирование

SELECT * FROM search_text_param('', p_student_id := 1);
-- student_id | group_id | param_name      | value
--          1 |        1 | extra_education | музыкальная школа
--          1 |        1 | hobby           | шахматы
```

### 3.4 Поиск в виде ассоциативного массива

search_text_param_map(search_term, param_name DEFAULT NULL, group_id DEFAULT NULL) -> jsonb

Реализует требование задания для случая, когда студент не указан: возвращает jsonb-объект, ключами которого служат идентификаторы студентов, а значениями найденные значения параметра. Если у студента найдено несколько значений, они возвращаются массивом. Если ничего не найдено, результат равен пустому объекту.

```sql
SELECT search_text_param_map('е', 'hobby');
-- {"2": "рисование", "3": "программирование"}

SELECT search_text_param_map('е');
-- {"2": "рисование", "3": ["нет", "программирование"]}

SELECT search_text_param_map('zzz');
-- {}
```

---

## 4. Проверка

Функции, триггеры и EAV применены на PostgreSQL к базе из задания 1 (файлы functions.sql, triggers.sql, eav.sql) и проверены:

- результаты восьми функций сверены с независимыми запросами без функций (средние, число отличников, число студентов с несданными экзаменами, пропуски по студенту, группе, направлению и преподавателю), все значения совпали; сумма пропусков студентов группы 1 равна значению для группы (110);
- триггер проверки оценки отклоняет оценку 7, триггер проверки преподавателя отклоняет преподавателя, не назначенного на предмет, корректная оценка проходит;
- три агрегатные таблицы совпали с прямым подсчётом после вставки и после изменения оценки;
- функции EAV сверены с прямым подсчётом по таблицам параметров;
- файл demo_queries.sql выполняется целиком без ошибок, пункты меню client.py отрабатывают, ошибки выдаются только в сценариях, где триггер должен отклонить оценку.

---

## 5. Файлы решения

| Файл             | Содержимое                                             |
|------------------|--------------------------------------------------------|
| functions.sql    | 8 хранимых функций PL/pgSQL                           |
| triggers.sql     | 5 триггеров + агрегатные таблицы + ALTER TABLE         |
| eav.sql          | EAV-схема, функции, демонстрационные данные            |
| demo_queries.sql | SQL-запросы для демонстрации каждой функции и триггера |
| client.py        | Python-клиент с текстовым меню (psycopg2)              |
| report.md        | Настоящий отчёт                                        |

## 5. Запуск клиента

```bash
pip install psycopg2-binary

export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=university
export DB_USER=postgres
export DB_PASSWORD=secret

python client.py
```

## 6. Порядок применения SQL-файлов

```bash
psql -d university -f functions.sql
psql -d university -f triggers.sql
psql -d university -f eav.sql
psql -d university -f demo_queries.sql
```
