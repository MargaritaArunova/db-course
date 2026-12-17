-- Схема университетской базы данных (PostgreSQL), третья нормальная форма.
-- Скрипт пересоздаёт все таблицы, поэтому его можно запускать повторно.

BEGIN;

DROP TABLE IF EXISTS attendance, lessons, class_times, grades, program_subjects,
                     subjects, teachers, phones, students, groups, programs CASCADE;

-- Направления обучения; код направления служит его номером.
CREATE TABLE programs (
    id   SERIAL       PRIMARY KEY,
    code VARCHAR(16)  NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE groups (
    id         SERIAL      PRIMARY KEY,
    name       VARCHAR(20) NOT NULL UNIQUE,
    program_id INTEGER     NOT NULL REFERENCES programs (id)
);

-- Студенты; бюджетная или внебюджетная форма обучения хранится признаком is_budget.
CREATE TABLE students (
    id           SERIAL       PRIMARY KEY,
    last_name    VARCHAR(60)  NOT NULL,
    first_name   VARCHAR(60)  NOT NULL,
    middle_name  VARCHAR(60),
    birth_date   DATE         NOT NULL,
    city         VARCHAR(80)  NOT NULL,
    street       VARCHAR(120) NOT NULL,
    house_number VARCHAR(10)  NOT NULL,
    email        VARCHAR(120) NOT NULL UNIQUE,
    group_id     INTEGER      NOT NULL REFERENCES groups (id),
    is_budget    BOOLEAN      NOT NULL DEFAULT TRUE
);

-- Телефоны вынесены в отдельную таблицу, чтобы их число было неограниченным.
CREATE TABLE phones (
    id         SERIAL      PRIMARY KEY,
    student_id INTEGER     NOT NULL REFERENCES students (id) ON DELETE CASCADE,
    phone      VARCHAR(20) NOT NULL,
    UNIQUE (student_id, phone)
);

CREATE TABLE teachers (
    id          SERIAL      PRIMARY KEY,
    last_name   VARCHAR(60) NOT NULL,
    first_name  VARCHAR(60) NOT NULL,
    middle_name VARCHAR(60)
);

CREATE TABLE subjects (
    id   SERIAL       PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE
);

-- Набор предметов направления и назначенный на каждый предмет преподаватель.
CREATE TABLE program_subjects (
    id         SERIAL  PRIMARY KEY,
    program_id INTEGER NOT NULL REFERENCES programs (id),
    subject_id INTEGER NOT NULL REFERENCES subjects (id),
    teacher_id INTEGER NOT NULL REFERENCES teachers (id),
    UNIQUE (program_id, subject_id)
);

-- Оценка может быть NULL или строка может отсутствовать вовсе: это означает, что оценки нет.
CREATE TABLE grades (
    id         SERIAL   PRIMARY KEY,
    student_id INTEGER  NOT NULL REFERENCES students (id) ON DELETE CASCADE,
    subject_id INTEGER  NOT NULL REFERENCES subjects (id),
    grade      SMALLINT CHECK (grade IN (2, 3, 4, 5)),
    UNIQUE (student_id, subject_id)
);

-- Время проведения пар.
CREATE TABLE class_times (
    id          SERIAL   PRIMARY KEY,
    pair_number SMALLINT NOT NULL UNIQUE,
    start_time  TIME     NOT NULL,
    end_time    TIME     NOT NULL,
    CHECK (end_time > start_time)
);

-- Проведённое занятие группы по предмету с конкретным преподавателем.
CREATE TABLE lessons (
    id            SERIAL  PRIMARY KEY,
    lesson_date   DATE    NOT NULL,
    subject_id    INTEGER NOT NULL REFERENCES subjects (id),
    teacher_id    INTEGER NOT NULL REFERENCES teachers (id),
    group_id      INTEGER NOT NULL REFERENCES groups (id),
    class_time_id INTEGER NOT NULL REFERENCES class_times (id),
    UNIQUE (lesson_date, group_id, class_time_id)
);

-- Посещаемость: present = TRUE означает, что студент был на занятии.
CREATE TABLE attendance (
    id         SERIAL  PRIMARY KEY,
    lesson_id  INTEGER NOT NULL REFERENCES lessons (id) ON DELETE CASCADE,
    student_id INTEGER NOT NULL REFERENCES students (id) ON DELETE CASCADE,
    present    BOOLEAN NOT NULL,
    UNIQUE (lesson_id, student_id)
);

-- Индексы по внешним ключам ускоряют соединения и каскадные операции.
CREATE INDEX idx_groups_program        ON groups (program_id);
CREATE INDEX idx_students_group        ON students (group_id);
CREATE INDEX idx_students_last_name    ON students (last_name);
CREATE INDEX idx_phones_student        ON phones (student_id);
CREATE INDEX idx_program_subjects_prog ON program_subjects (program_id);
CREATE INDEX idx_program_subjects_tch  ON program_subjects (teacher_id);
CREATE INDEX idx_grades_subject        ON grades (subject_id);
CREATE INDEX idx_lessons_subject       ON lessons (subject_id);
CREATE INDEX idx_lessons_teacher       ON lessons (teacher_id);
CREATE INDEX idx_lessons_group         ON lessons (group_id);
CREATE INDEX idx_attendance_student    ON attendance (student_id);

COMMIT;
