"""Генератор data.sql для задания 1: детерминированные тестовые данные (seed фиксирован)."""
import random
from datetime import date, timedelta

random.seed(20261216)

PROGRAMS = [
    ("09.03.01", "Информатика и вычислительная техника", "ИВТ"),
    ("01.03.04", "Прикладная математика", "ПМ"),
    ("10.03.01", "Информационная безопасность", "ИБ"),
    ("38.03.01", "Экономика", "ЭК"),
    ("11.03.01", "Радиотехника", "РТ"),
]

SUBJECTS = ["Математика", "Программирование", "Базы данных", "Физика",
            "Английский язык", "Экономика", "Философия"]

TEACHERS = [
    ("Иванов", "Сергей", "Петрович"),
    ("Петрова", "Ольга", "Николаевна"),
    ("Сидоров", "Алексей", "Викторович"),
    ("Кузнецова", "Марина", "Андреевна"),
    ("Морозов", "Дмитрий", "Игоревич"),
]

# Индексы предметов и преподавателей (с нуля).
SUBJECT_TEACHER = {0: 0, 3: 0, 1: 1, 2: 1, 4: 2, 5: 3, 6: 4}

PROGRAM_SUBJECTS = {
    0: [0, 1, 2, 4],
    1: [0, 3, 1],
    2: [0, 2, 1, 4],
    3: [5, 0, 6, 4],
    4: [3, 0, 4],
}

CLASS_TIMES = [
    (1, "08:00", "09:30"), (2, "09:40", "11:10"), (3, "11:30", "13:00"),
    (4, "13:30", "15:00"), (5, "15:10", "16:40"), (6, "16:50", "18:20"),
]

MALE_SURNAMES = ["Андреев", "Антонов", "Агафонов", "Алексеев", "Абрамов", "Белов", "Борисов", "Волков",
                 "Васильев", "Герасимов", "Громов", "Дмитриев", "Егоров", "Жуков", "Зайцев", "Исаев",
                 "Карпов", "Козлов", "Лебедев", "Макаров", "Назаров", "Орлов", "Попов", "Романов",
                 "Соколов", "Тихонов", "Устинов", "Фролов", "Харитонов", "Чернов", "Шилов", "Яковлев",
                 "Смирнов", "Новиков", "Фёдоров", "Михайлов", "Беляев", "Комаров", "Ильин", "Крылов"]
FEMALE_SURNAMES = [s + "а" for s in MALE_SURNAMES]
MALE_NAMES = ["Александр", "Алексей", "Андрей", "Артём", "Борис", "Владимир", "Георгий", "Данил", "Денис",
              "Дмитрий", "Евгений", "Иван", "Игорь", "Кирилл", "Максим", "Михаил", "Никита", "Николай",
              "Олег", "Павел", "Роман", "Сергей", "Тимофей", "Юрий"]
FEMALE_NAMES = ["Анастасия", "Анна", "Валерия", "Вера", "Виктория", "Дарья", "Екатерина", "Елена", "Ирина",
                "Ксения", "Лариса", "Мария", "Милана", "Наталья", "Ольга", "Полина", "Светлана", "София",
                "Татьяна", "Юлия", "Алина", "Диана", "Алиса", "Арина"]
MALE_PATR = ["Александрович", "Алексеевич", "Андреевич", "Борисович", "Владимирович", "Дмитриевич",
             "Евгеньевич", "Иванович", "Игоревич", "Максимович", "Михайлович", "Николаевич",
             "Олегович", "Павлович", "Сергеевич", "Юрьевич"]
FEMALE_PATR = [p[:-2] + "на" for p in MALE_PATR]

CITIES = ["Москва", "Санкт-Петербург", "Казань", "Нижний Новгород", "Самара", "Екатеринбург",
          "Тула", "Воронеж", "Ростов-на-Дону", "Новосибирск"]
STREETS = ["Ленина", "Мира", "Советская", "Гагарина", "Садовая", "Школьная", "Пушкина", "Кирова",
           "Центральная", "Лесная", "Молодёжная", "Набережная", "Парковая", "Зелёная", "Полевая"]

TRANSLIT = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
                    ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p",
                     "r", "s", "t", "u", "f", "kh", "ts", "ch", "sh", "shch", "", "y", "", "e", "yu", "ya"]))


def translit(text):
    return "".join(TRANSLIT.get(ch, ch) for ch in text.lower())


def q(value):
    if value is None:
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def make_student(group_id, ability):
    male = random.random() < 0.5
    if male:
        surname, name, patr = random.choice(MALE_SURNAMES), random.choice(MALE_NAMES), random.choice(MALE_PATR)
    else:
        surname, name, patr = random.choice(FEMALE_SURNAMES), random.choice(FEMALE_NAMES), random.choice(FEMALE_PATR)
    birth = date(2003, 1, 1) + timedelta(days=random.randint(0, 365 * 4 + 1))
    return {
        "last": surname, "first": name, "middle": patr, "birth": birth,
        "city": random.choice(CITIES), "street": random.choice(STREETS),
        "house": str(random.randint(1, 150)) + random.choice(["", "", "", "А", "Б"]),
        "group": group_id, "budget": random.random() < 0.65, "ability": ability,
    }


def random_phone():
    return "+7 (9%02d) %03d-%02d-%02d" % (random.randint(0, 99), random.randint(0, 999),
                                          random.randint(0, 99), random.randint(0, 99))


def main():
    out = ["-- Тестовые данные, сгенерированные скриптом generate_data.py.", "", "BEGIN;", ""]

    out.append("INSERT INTO programs (id, code, name) VALUES")
    out.append(",\n".join("  (%d, %s, %s)" % (i + 1, q(c), q(n)) for i, (c, n, _) in enumerate(PROGRAMS)) + ";")
    out.append("")

    groups = []
    sizes = [15, 17, 16, 18, 15, 19, 16, 15, 17, 20, 15, 16, 18, 17, 15]
    gid = 0
    for pi, (_, _, short) in enumerate(PROGRAMS):
        for k in range(1, 4):
            gid += 1
            groups.append({"id": gid, "program": pi, "name": "%s-10%d" % (short, k), "size": sizes[gid - 1]})
    out.append("INSERT INTO groups (id, name, program_id) VALUES")
    out.append(",\n".join("  (%d, %s, %d)" % (g["id"], q(g["name"]), g["program"] + 1) for g in groups) + ";")
    out.append("")

    students = []
    for g in groups:
        for _ in range(g["size"]):
            r = random.random()
            ability = "strong" if r < 0.15 else ("weak" if r > 0.78 else "mid")
            students.append(make_student(g["id"], ability))
    used_emails = set()
    for i, s in enumerate(students, start=1):
        s["id"] = i
        base = "%s.%s" % (translit(s["first"])[0], translit(s["last"]))
        email = "%s@univ.example" % base
        if email in used_emails:
            email = "%s%d@univ.example" % (base, i)
        used_emails.add(email)
        s["email"] = email

    out.append("INSERT INTO students (id, last_name, first_name, middle_name, birth_date, city, street, "
               "house_number, email, group_id, is_budget) VALUES")
    out.append(",\n".join(
        "  (%d, %s, %s, %s, %s, %s, %s, %s, %s, %d, %s)" % (
            s["id"], q(s["last"]), q(s["first"]), q(s["middle"]), q(s["birth"].isoformat()), q(s["city"]),
            q(s["street"]), q(s["house"]), q(s["email"]), s["group"], "TRUE" if s["budget"] else "FALSE")
        for s in students) + ";")
    out.append("")

    phones = []
    for s in students:
        numbers = set()
        while len(numbers) < random.choice([1, 1, 2, 2, 3]):
            numbers.add(random_phone())
        phones.extend((s["id"], n) for n in sorted(numbers))
    out.append("INSERT INTO phones (student_id, phone) VALUES")
    out.append(",\n".join("  (%d, %s)" % (sid, q(p)) for sid, p in phones) + ";")
    out.append("")

    out.append("INSERT INTO teachers (id, last_name, first_name, middle_name) VALUES")
    out.append(",\n".join("  (%d, %s, %s, %s)" % (i + 1, q(a), q(b), q(c)) for i, (a, b, c) in enumerate(TEACHERS)) + ";")
    out.append("")
    out.append("INSERT INTO subjects (id, name) VALUES")
    out.append(",\n".join("  (%d, %s)" % (i + 1, q(n)) for i, n in enumerate(SUBJECTS)) + ";")
    out.append("")

    ps_rows = []
    for pi, subs in PROGRAM_SUBJECTS.items():
        for si in subs:
            ps_rows.append((pi + 1, si + 1, SUBJECT_TEACHER[si] + 1))
    out.append("INSERT INTO program_subjects (program_id, subject_id, teacher_id) VALUES")
    out.append(",\n".join("  (%d, %d, %d)" % r for r in ps_rows) + ";")
    out.append("")

    grade_rows = []
    pairs_total = pairs_graded = 0
    graded_students = set()
    group_program = {g["id"]: g["program"] for g in groups}
    for s in students:
        for si in PROGRAM_SUBJECTS[group_program[s["group"]]]:
            pairs_total += 1
            ab = s["ability"]
            if ab == "strong":
                grade, missing = 5 if random.random() < 0.85 else 4, 0.0
            elif ab == "weak":
                grade = random.choices([2, 3, 4], [0.35, 0.45, 0.20])[0]
                missing = 0.10
            else:
                grade = random.choices([3, 4, 5, 2], [0.30, 0.40, 0.22, 0.08])[0]
                missing = 0.03
            if random.random() < missing:
                continue
            pairs_graded += 1
            graded_students.add(s["id"])
            grade_rows.append((s["id"], si + 1, grade))
    out.append("INSERT INTO grades (student_id, subject_id, grade) VALUES")
    out.append(",\n".join("  (%d, %d, %d)" % r for r in grade_rows) + ";")
    out.append("")

    out.append("INSERT INTO class_times (pair_number, start_time, end_time) VALUES")
    out.append(",\n".join("  (%d, %s, %s)" % (n, q(a), q(b)) for n, a, b in CLASS_TIMES) + ";")
    out.append("")

    # Посещаемость ведётся для трёх групп из разных направлений: ИВТ-101, ПМ-102, ЭК-103.
    attendance_groups = [1, 5, 12]
    days = [date(2026, 9, 7) + timedelta(days=i) for i in range(0, 28) if (date(2026, 9, 7) + timedelta(days=i)).weekday() < 5]
    lesson_rows, att_rows = [], []
    lesson_id = 0
    for g_id in attendance_groups:
        pi = group_program[g_id]
        subs = PROGRAM_SUBJECTS[pi]
        members = [s for s in students if s["group"] == g_id]
        for s in members:
            s["attend_p"] = random.choice([0.95, 0.9, 0.85, 0.75, 0.6])
        n = 0
        for d in days:
            for slot in (1, 2):
                si = subs[n % len(subs)]
                n += 1
                lesson_id += 1
                lesson_rows.append((lesson_id, d.isoformat(), si + 1, SUBJECT_TEACHER[si] + 1, g_id, slot))
                for s in members:
                    att_rows.append((lesson_id, s["id"], random.random() < s["attend_p"]))
    out.append("INSERT INTO lessons (id, lesson_date, subject_id, teacher_id, group_id, class_time_id) VALUES")
    out.append(",\n".join("  (%d, %s, %d, %d, %d, %d)" % (a, q(b), c, d, e, f) for a, b, c, d, e, f in lesson_rows) + ";")
    out.append("")
    out.append("INSERT INTO attendance (lesson_id, student_id, present) VALUES")
    out.append(",\n".join("  (%d, %d, %s)" % (a, b, "TRUE" if c else "FALSE") for a, b, c in att_rows) + ";")
    out.append("")

    for table in ("programs", "groups", "students", "teachers", "subjects", "lessons"):
        out.append("SELECT setval(pg_get_serial_sequence('%s', 'id'), (SELECT MAX(id) FROM %s));" % (table, table))
    out.append("")
    out.append("COMMIT;")

    with open("data.sql", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    print("students:", len(students), "phones:", len(phones), "grades:", len(grade_rows),
          "graded pairs: %.1f%%" % (100.0 * pairs_graded / pairs_total),
          "students with grades: %.1f%%" % (100.0 * len(graded_students) / len(students)),
          "lessons:", len(lesson_rows), "attendance:", len(att_rows))


if __name__ == "__main__":
    main()
