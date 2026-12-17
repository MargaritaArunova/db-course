"""Создаёт коллекции MongoDB для задания 2 и заполняет их тестовыми данными (seed фиксирован)."""
import os
import random
from datetime import date, datetime, timedelta

from pymongo import ASCENDING, MongoClient

random.seed(20261216)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.environ.get("MONGO_DB", "university")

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
# Индексы с нуля: предмет -> преподаватель и направление -> предметы.
SUBJECT_TEACHER = {0: 0, 3: 0, 1: 1, 2: 1, 4: 2, 5: 3, 6: 4}
PROGRAM_SUBJECTS = {0: [0, 1, 2, 4], 1: [0, 3, 1], 2: [0, 2, 1, 4], 3: [5, 0, 6, 4], 4: [3, 0, 4]}
CLASS_TIMES = [(1, "08:00", "09:30"), (2, "09:40", "11:10"), (3, "11:30", "13:00"),
               (4, "13:30", "15:00"), (5, "15:10", "16:40"), (6, "16:50", "18:20")]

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


def random_phone():
    return "+7 (9%02d) %03d-%02d-%02d" % (random.randint(0, 99), random.randint(0, 999),
                                          random.randint(0, 99), random.randint(0, 99))


def minutes(hhmm):
    return int(hhmm[:2]) * 60 + int(hhmm[3:])


def to_dt(d):
    return datetime(d.year, d.month, d.day)


def build():
    programs = [{"_id": i + 1, "code": c, "name": n} for i, (c, n, _) in enumerate(PROGRAMS)]

    sizes = [15, 17, 16, 18, 15, 19, 16, 15, 17, 20, 15, 16, 18, 17, 15]
    groups = []
    for pi, (_, _, short) in enumerate(PROGRAMS):
        for k in range(1, 4):
            gid = len(groups) + 1
            groups.append({"_id": gid, "name": "%s-10%d" % (short, k), "program_id": pi + 1, "_size": sizes[gid - 1]})
    group_program = {g["_id"]: g["program_id"] - 1 for g in groups}

    students, abilities = [], {}
    used_emails = set()
    for g in groups:
        for _ in range(g["_size"]):
            male = random.random() < 0.5
            if male:
                last, first, mid = random.choice(MALE_SURNAMES), random.choice(MALE_NAMES), random.choice(MALE_PATR)
            else:
                last, first, mid = random.choice(FEMALE_SURNAMES), random.choice(FEMALE_NAMES), random.choice(FEMALE_PATR)
            sid = len(students) + 1
            email = "%s.%s@univ.example" % (translit(first)[0], translit(last))
            if email in used_emails:
                email = "%s.%s%d@univ.example" % (translit(first)[0], translit(last), sid)
            used_emails.add(email)
            numbers = set()
            while len(numbers) < random.choice([1, 1, 2, 2, 3]):
                numbers.add(random_phone())
            r = random.random()
            abilities[sid] = "strong" if r < 0.15 else ("weak" if r > 0.78 else "mid")
            students.append({
                "_id": sid, "last_name": last, "first_name": first, "middle_name": mid,
                "birth_date": to_dt(date(2003, 1, 1) + timedelta(days=random.randint(0, 365 * 4 + 1))),
                "address": {"city": random.choice(CITIES), "street": random.choice(STREETS),
                            "house": str(random.randint(1, 150)) + random.choice(["", "", "", "А", "Б"])},
                "phones": sorted(numbers), "email": email,
                "group_id": g["_id"], "is_budget": random.random() < 0.65,
            })
    for g in groups:
        del g["_size"]

    teachers = [{"_id": i + 1, "last_name": a, "first_name": b, "middle_name": c} for i, (a, b, c) in enumerate(TEACHERS)]
    subjects = [{"_id": i + 1, "name": n} for i, n in enumerate(SUBJECTS)]
    program_subjects = [
        {"program_id": pi + 1, "subject_id": si + 1, "teacher_id": SUBJECT_TEACHER[si] + 1}
        for pi, subs in PROGRAM_SUBJECTS.items() for si in subs
    ]

    grades = []
    for s in students:
        for si in PROGRAM_SUBJECTS[group_program[s["group_id"]]]:
            ab = abilities[s["_id"]]
            if ab == "strong":
                grade, missing = (5 if random.random() < 0.85 else 4), 0.0
            elif ab == "weak":
                grade, missing = random.choices([2, 3, 4], [0.35, 0.45, 0.20])[0], 0.10
            else:
                grade, missing = random.choices([3, 4, 5, 2], [0.30, 0.40, 0.22, 0.08])[0], 0.03
            if random.random() >= missing:
                grades.append({"student_id": s["_id"], "subject_id": si + 1, "grade": grade})

    # duration_minutes вычисляется из start_time и end_time и хранится для удобства агрегаций.
    class_times = [{"_id": n, "pair_number": n, "start_time": a, "end_time": b,
                    "duration_minutes": minutes(b) - minutes(a)} for n, a, b in CLASS_TIMES]

    # Посещаемость ведётся для трёх групп из разных направлений: ИВТ-101, ПМ-102, ЭК-103.
    days = [d for d in (date(2026, 9, 7) + timedelta(days=i) for i in range(28)) if d.weekday() < 5]
    lessons, attendance = [], []
    for g_id in (1, 5, 12):
        subs = PROGRAM_SUBJECTS[group_program[g_id]]
        members = [s["_id"] for s in students if s["group_id"] == g_id]
        prob = {m: random.choice([0.95, 0.9, 0.85, 0.75, 0.6]) for m in members}
        n = 0
        for d in days:
            for slot in (1, 2):
                si = subs[n % len(subs)]
                n += 1
                lid = len(lessons) + 1
                lessons.append({"_id": lid, "lesson_date": to_dt(d), "subject_id": si + 1,
                                "teacher_id": SUBJECT_TEACHER[si] + 1, "group_id": g_id, "class_time_id": slot})
                for m in members:
                    attendance.append({"lesson_id": lid, "student_id": m, "present": random.random() < prob[m]})

    return {"programs": programs, "groups": groups, "students": students, "teachers": teachers,
            "subjects": subjects, "program_subjects": program_subjects, "grades": grades,
            "class_times": class_times, "lessons": lessons, "attendance": attendance}


def main():
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB]
    data = build()
    for name, docs in data.items():
        db[name].drop()
        db[name].insert_many(docs)
        print("%-18s %d документов" % (name, len(docs)))

    db.programs.create_index("name", unique=True)
    db.groups.create_index("name", unique=True)
    db.groups.create_index("program_id")
    db.students.create_index("email", unique=True)
    db.students.create_index("group_id")
    db.students.create_index([("last_name", ASCENDING), ("first_name", ASCENDING)])
    db.program_subjects.create_index([("program_id", ASCENDING), ("subject_id", ASCENDING)], unique=True)
    db.grades.create_index([("student_id", ASCENDING), ("subject_id", ASCENDING)], unique=True)
    db.lessons.create_index([("lesson_date", ASCENDING), ("group_id", ASCENDING), ("class_time_id", ASCENDING)], unique=True)
    db.lessons.create_index("teacher_id")
    db.attendance.create_index([("lesson_id", ASCENDING), ("student_id", ASCENDING)], unique=True)
    db.attendance.create_index("student_id")
    print("Готово: база %s на %s" % (MONGO_DB, MONGO_URI))


if __name__ == "__main__":
    main()
