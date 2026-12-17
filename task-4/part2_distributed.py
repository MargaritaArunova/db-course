"""Задание 4, часть 2: запросы задания 1 при распределённой схеме данных.
ВМ1 хранит университетскую систему, ВМ2 только личные данные студентов; соединение выполняется в Python."""
import os
import sys
from datetime import date

import psycopg2

MONTHS = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август",
          "сентябрь", "октябрь", "ноябрь", "декабрь"]


def connect(prefix, default_db):
    return psycopg2.connect(
        host=os.environ.get(prefix + "_HOST", "localhost"),
        port=os.environ.get(prefix + "_PORT", "5432"),
        dbname=os.environ.get(prefix + "_DB", default_db),
        user=os.environ.get(prefix + "_USER", "postgres"),
        password=os.environ.get(prefix + "_PASSWORD", ""),
    )


def fetch(conn, sql, params=None):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    conn.rollback()
    return rows


def personal(conn2, ids=None, where="", params=()):
    """Личные данные с ВМ2: словарь {id студента: данные}; ids ограничивает выборку."""
    sql = "SELECT id, last_name, first_name, middle_name, birth_date FROM students"
    if ids is not None:
        sql += " WHERE id = ANY(%s)"
        params = (list(ids),)
    elif where:
        sql += " WHERE " + where
    keys = ("last", "first", "middle", "birth")
    return {r[0]: dict(zip(keys, r[1:])) for r in fetch(conn2, sql, params)}


def fio(p):
    return ("%s %s %s" % (p["last"], p["first"], p["middle"] or "")).strip()


def short(p):
    mid = (p["middle"][0] + ".") if p["middle"] else ""
    return "%s %s.%s" % (p["last"], p["first"][0], mid)


def sort_key(p):
    return tuple((p[k] or "").lower().replace("ё", "е") for k in ("last", "first", "middle"))


def age(birth, today):
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


# Группа и направление студента (таблица student_enrollment живёт на ВМ1).
ENROLL = ("SELECT e.id, g.name, p.name, e.is_budget FROM student_enrollment e "
          "JOIN groups g ON g.id = e.group_id JOIN programs p ON p.id = g.program_id ")


# ---------------------------------------------------------------- Часть 1

def q_1_1(c1, c2, program="Информатика и вычислительная техника"):
    rows = fetch(c1, ENROLL + "WHERE p.name = %s", (program,))
    people = personal(c2, [r[0] for r in rows])
    rows.sort(key=lambda r: (r[1],) + sort_key(people[r[0]]))
    return (["группа", "фио", "форма_обучения"],
            [(r[1], fio(people[r[0]]), "бюджет" if r[3] else "внебюджет") for r in rows])


def q_1_2(c1, c2, letter="А"):
    people = personal(c2, where="last_name LIKE %s", params=(letter + "%",))
    rows = fetch(c1, ENROLL + "WHERE e.id = ANY(%s)", (list(people),))
    rows.sort(key=lambda r: sort_key(people[r[0]]))
    return ["фио", "группа", "направление"], [(fio(people[r[0]]), r[1], r[2]) for r in rows]


def q_1_3(c1, c2):
    people = personal(c2)
    rows = fetch(c1, ENROLL)
    rows.sort(key=lambda r: (people[r[0]]["birth"].month, people[r[0]]["birth"].day, people[r[0]]["last"]))
    return (["месяц", "день", "студент", "группа", "направление"],
            [(MONTHS[people[r[0]]["birth"].month - 1], people[r[0]]["birth"].day, short(people[r[0]]), r[1], r[2])
             for r in rows])


def q_1_4(c1, c2):
    people = personal(c2)
    today = date.today()
    ordered = sorted(people.values(), key=sort_key)
    return (["фио", "дата_рождения", "возраст"],
            [(fio(p), p["birth"], age(p["birth"], today)) for p in ordered])


def q_1_5(c1, c2):
    month = date.today().month
    people = personal(c2, where="EXTRACT(MONTH FROM birth_date) = %s", params=(month,))
    rows = fetch(c1, ENROLL + "WHERE e.id = ANY(%s)", (list(people),))
    rows.sort(key=lambda r: (people[r[0]]["birth"].day, people[r[0]]["last"]))
    return ["фио", "дата_рождения", "группа"], [(fio(people[r[0]]), people[r[0]]["birth"], r[1]) for r in rows]


def q_1_6(c1, c2):
    rows = fetch(c1, "SELECT p.name, COUNT(e.id) FROM programs p LEFT JOIN groups g ON g.program_id = p.id "
                     "LEFT JOIN student_enrollment e ON e.group_id = g.id GROUP BY p.id, p.name ORDER BY p.name")
    return ["направление", "студентов"], rows


def q_1_7(c1, c2):
    rows = fetch(c1, "SELECT g.name, p.code, p.name, COUNT(*) FILTER (WHERE e.is_budget), "
                     "COUNT(*) FILTER (WHERE NOT e.is_budget) FROM groups g JOIN programs p ON p.id = g.program_id "
                     "LEFT JOIN student_enrollment e ON e.group_id = g.id GROUP BY g.id, g.name, p.code, p.name "
                     "ORDER BY g.name")
    return ["группа", "номер_направления", "направление", "бюджет", "внебюджет"], rows


# ---------------------------------------------------------------- Часть 2

def q_2_1(c1, c2):
    rows = fetch(c1, "SELECT sb.name, t.last_name || ' ' || t.first_name || ' ' || COALESCE(t.middle_name, ''), g.name "
                     "FROM program_subjects ps JOIN subjects sb ON sb.id = ps.subject_id "
                     "JOIN teachers t ON t.id = ps.teacher_id JOIN groups g ON g.program_id = ps.program_id "
                     "ORDER BY sb.name, g.name")
    return ["предмет", "преподаватель", "группа"], rows


def q_2_2(c1, c2):
    rows = fetch(c1, "WITH cnt AS (SELECT sb.name AS n, COUNT(e.id) AS c FROM program_subjects ps "
                     "JOIN subjects sb ON sb.id = ps.subject_id JOIN groups g ON g.program_id = ps.program_id "
                     "JOIN student_enrollment e ON e.group_id = g.id GROUP BY sb.id, sb.name) "
                     "SELECT n, c FROM cnt WHERE c = (SELECT MAX(c) FROM cnt)")
    return ["предмет", "студентов"], rows


def q_2_3(c1, c2):
    rows = fetch(c1, "SELECT t.last_name || ' ' || t.first_name || ' ' || COALESCE(t.middle_name, ''), "
                     "COUNT(DISTINCT e.id) AS c FROM teachers t LEFT JOIN program_subjects ps ON ps.teacher_id = t.id "
                     "LEFT JOIN groups g ON g.program_id = ps.program_id "
                     "LEFT JOIN student_enrollment e ON e.group_id = g.id "
                     "GROUP BY t.id, t.last_name, t.first_name, t.middle_name ORDER BY c DESC, 1")
    return ["преподаватель", "студентов"], rows


def q_2_4(c1, c2):
    rows = fetch(c1, "SELECT sb.name, COUNT(e.id), COUNT(*) FILTER (WHERE gr.grade >= 3), "
                     "ROUND(100.0 * COUNT(*) FILTER (WHERE gr.grade >= 3) / COUNT(e.id), 1) "
                     "FROM program_subjects ps JOIN subjects sb ON sb.id = ps.subject_id "
                     "JOIN groups g ON g.program_id = ps.program_id JOIN student_enrollment e ON e.group_id = g.id "
                     "LEFT JOIN grades gr ON gr.student_id = e.id AND gr.subject_id = ps.subject_id "
                     "GROUP BY sb.id, sb.name ORDER BY sb.name")
    return ["предмет", "студентов", "сдали", "доля_сдавших_процент"], rows


def q_2_5(c1, c2):
    rows = fetch(c1, "SELECT sb.name, ROUND(AVG(gr.grade), 2) FROM grades gr JOIN subjects sb ON sb.id = gr.subject_id "
                     "WHERE gr.grade >= 3 GROUP BY sb.id, sb.name ORDER BY sb.name")
    return ["предмет", "средняя_оценка"], rows


def q_2_6(c1, c2):
    rows = fetch(c1, "WITH a AS (SELECT g.name AS n, ROUND(AVG(COALESCE(gr.grade, 2)), 3) AS m FROM groups g "
                     "JOIN student_enrollment e ON e.group_id = g.id "
                     "JOIN program_subjects ps ON ps.program_id = g.program_id "
                     "LEFT JOIN grades gr ON gr.student_id = e.id AND gr.subject_id = ps.subject_id "
                     "GROUP BY g.id, g.name) SELECT n, m FROM a WHERE m = (SELECT MAX(m) FROM a)")
    return ["группа", "средняя"], rows


def q_2_7(c1, c2):
    rows = fetch(c1, "SELECT e.id, g.name FROM student_enrollment e JOIN groups g ON g.id = e.group_id "
                     "WHERE NOT EXISTS (SELECT 1 FROM program_subjects ps LEFT JOIN grades gr "
                     "ON gr.student_id = e.id AND gr.subject_id = ps.subject_id "
                     "WHERE ps.program_id = g.program_id AND gr.grade IS DISTINCT FROM 5)")
    people = personal(c2, [r[0] for r in rows])
    rows.sort(key=lambda r: (r[1], people[r[0]]["last"]))
    return ["фио", "группа"], [(fio(people[r[0]]), r[1]) for r in rows]


def q_2_8(c1, c2):
    rows = fetch(c1, "SELECT e.id, g.name, COUNT(*) FROM student_enrollment e JOIN groups g ON g.id = e.group_id "
                     "JOIN program_subjects ps ON ps.program_id = g.program_id "
                     "LEFT JOIN grades gr ON gr.student_id = e.id AND gr.subject_id = ps.subject_id "
                     "WHERE gr.grade IS NULL OR gr.grade = 2 GROUP BY e.id, g.name HAVING COUNT(*) >= 2")
    people = personal(c2, [r[0] for r in rows])
    rows.sort(key=lambda r: (-r[2], fio(people[r[0]])))
    return ["фио", "группа", "несдано"], [(fio(people[r[0]]), r[1], r[2]) for r in rows]


# ---------------------------------------------------------------- Часть 3

def attendance_by_subject(c1, c2, subject, present):
    rows = fetch(c1, "SELECT a.student_id, g.name, COUNT(*) FROM attendance a JOIN lessons l ON l.id = a.lesson_id "
                     "JOIN subjects sb ON sb.id = l.subject_id JOIN student_enrollment e ON e.id = a.student_id "
                     "JOIN groups g ON g.id = e.group_id WHERE sb.name = %s AND a.present = %s "
                     "GROUP BY a.student_id, g.name", (subject, present))
    people = personal(c2, [r[0] for r in rows])
    rows.sort(key=lambda r: (r[1], people[r[0]]["last"], people[r[0]]["first"]))
    return ["студент", "группа", "количество"], [("%s %s" % (people[r[0]]["last"], people[r[0]]["first"]), r[1], r[2])
                                                  for r in rows]


def q_3_1(c1, c2, subject="Математика"):
    return attendance_by_subject(c1, c2, subject, True)


def q_3_2(c1, c2, subject="Математика"):
    return attendance_by_subject(c1, c2, subject, False)


def q_3_3(c1, c2, teacher="Иванов"):
    rows = fetch(c1, "SELECT l.lesson_date, ct.pair_number, sb.name, g.name, COUNT(*) FILTER (WHERE a.present) "
                     "FROM lessons l JOIN teachers t ON t.id = l.teacher_id JOIN subjects sb ON sb.id = l.subject_id "
                     "JOIN groups g ON g.id = l.group_id JOIN class_times ct ON ct.id = l.class_time_id "
                     "LEFT JOIN attendance a ON a.lesson_id = l.id WHERE t.last_name = %s "
                     "GROUP BY l.id, l.lesson_date, ct.pair_number, sb.name, g.name "
                     "ORDER BY l.lesson_date, ct.pair_number", (teacher,))
    return ["дата", "пара", "предмет", "группа", "присутствовало"], rows


def q_3_4(c1, c2):
    rows = fetch(c1, "SELECT a.student_id, sb.name, SUM(ct.end_time - ct.start_time) FROM attendance a "
                     "JOIN lessons l ON l.id = a.lesson_id JOIN class_times ct ON ct.id = l.class_time_id "
                     "JOIN subjects sb ON sb.id = l.subject_id WHERE a.present GROUP BY a.student_id, sb.name")
    people = personal(c2, [r[0] for r in rows])
    rows.sort(key=lambda r: (people[r[0]]["last"], people[r[0]]["first"], r[1]))
    return ["студент", "предмет", "общее_время"], [("%s %s" % (people[r[0]]["last"], people[r[0]]["first"]), r[1], r[2])
                                                    for r in rows]


MENU = [
    ("1.1", "Списки групп по направлению", q_1_1, "Название направления"),
    ("1.2", "Студенты с фамилией на букву А", q_1_2, "Первая буква фамилии"),
    ("1.3", "Список для поздравления по месяцам", q_1_3, None),
    ("1.4", "Студенты с возрастом", q_1_4, None),
    ("1.5", "Дни рождения в текущем месяце", q_1_5, None),
    ("1.6", "Количество студентов по направлениям", q_1_6, None),
    ("1.7", "Бюджетные и внебюджетные места по группам", q_1_7, None),
    ("2.1", "Группы по предметам с преподавателем", q_2_1, None),
    ("2.2", "Дисциплина с максимумом студентов", q_2_2, None),
    ("2.3", "Студенты у каждого преподавателя", q_2_3, None),
    ("2.4", "Доля сдавших по дисциплинам", q_2_4, None),
    ("2.5", "Средняя оценка по предметам", q_2_5, None),
    ("2.6", "Группа с максимальной средней оценкой", q_2_6, None),
    ("2.7", "Отличники без несданных предметов", q_2_7, None),
    ("2.8", "Кандидаты на отчисление", q_2_8, None),
    ("3.1", "Посещённые занятия по предмету", q_3_1, "Предмет"),
    ("3.2", "Пропущенные занятия по предмету", q_3_2, "Предмет"),
    ("3.3", "Студенты на занятиях преподавателя", q_3_3, "Фамилия преподавателя"),
    ("3.4", "Время изучения предметов по студентам", q_3_4, None),
]


def print_table(columns, rows, limit=60):
    if not rows:
        print("(нет строк)")
        return
    shown = rows[:limit]
    widths = [max(len(c), *(len(str(r[i])) for r in shown)) for i, c in enumerate(columns)]
    print(" | ".join(c.ljust(w) for c, w in zip(columns, widths)))
    print("-+-".join("-" * w for w in widths))
    for r in shown:
        print(" | ".join(str(v).ljust(w) for v, w in zip(r, widths)))
    print("Строк: %d" % len(rows) if len(rows) <= limit else "... показано %d из %d строк" % (limit, len(rows)))


def main():
    try:
        c1, c2 = connect("VM1", "university"), connect("VM2", "university_personal")
    except psycopg2.Error as e:
        sys.exit("Ошибка подключения: %s" % e)
    try:
        while True:
            print("\nЗапросы:")
            for key, title, _, _ in MENU:
                print("  %s  %s" % (key, title))
            print("  q    выход")
            choice = input("Выберите запрос (например 1.3): ").strip().lower()
            if choice in ("q", "exit", "quit"):
                break
            item = next((m for m in MENU if m[0] == choice), None)
            if item is None:
                print("Неизвестный пункт.")
                continue
            args = []
            if item[3]:
                value = input("%s (Enter - значение по умолчанию): " % item[3]).strip()
                if value:
                    args.append(value)
            try:
                print()
                print_table(*item[2](c1, c2, *args))
            except psycopg2.Error as e:
                c1.rollback()
                c2.rollback()
                print("Ошибка выполнения: %s" % e)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        c1.close()
        c2.close()


if __name__ == "__main__":
    main()
