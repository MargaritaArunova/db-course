"""Запросы задания 2 на агрегационных конвейерах MongoDB. Каждая функция возвращает список документов."""
from datetime import datetime

RU = {"locale": "ru"}

MONTHS_RU = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август",
             "сентябрь", "октябрь", "ноябрь", "декабрь"]

FULL_NAME = {"$concat": ["$last_name", " ", "$first_name", " ", {"$ifNull": ["$middle_name", ""]}]}

# Присоединяет к студенту его группу (grp) и направление (prog).
STUDENT_GROUP_PROGRAM = [
    {"$lookup": {"from": "groups", "localField": "group_id", "foreignField": "_id", "as": "grp"}},
    {"$unwind": "$grp"},
    {"$lookup": {"from": "programs", "localField": "grp.program_id", "foreignField": "_id", "as": "prog"}},
    {"$unwind": "$prog"},
]

# Строит пары "студент - предмет его направления" с оценкой (null, если оценки нет).
STUDENT_SUBJECTS = [
    {"$lookup": {"from": "groups", "localField": "group_id", "foreignField": "_id", "as": "grp"}},
    {"$unwind": "$grp"},
    {"$lookup": {"from": "program_subjects", "localField": "grp.program_id",
                 "foreignField": "program_id", "as": "ps"}},
    {"$unwind": "$ps"},
    {"$lookup": {
        "from": "grades",
        "let": {"sid": "$_id", "subj": "$ps.subject_id"},
        "pipeline": [{"$match": {"$expr": {"$and": [{"$eq": ["$student_id", "$$sid"]},
                                                     {"$eq": ["$subject_id", "$$subj"]}]}}}],
        "as": "g"}},
    {"$project": {
        "_id": 0, "student_id": "$_id", "last_name": 1, "first_name": 1, "middle_name": 1,
        "group_id": 1, "group_name": "$grp.name", "subject_id": "$ps.subject_id",
        "grade": {"$ifNull": [{"$arrayElemAt": ["$g.grade", 0]}, None]}}},
]

NOT_PASSED = {"$or": [{"$eq": ["$grade", None]}, {"$lt": ["$grade", 3]}]}


def run(db, collection, pipeline):
    return list(db[collection].aggregate(pipeline, collation=RU))


def only_max(field):
    """Оставляет документы с максимальным значением поля (при равенстве остаются все)."""
    return [
        {"$group": {"_id": None, "max": {"$max": "$" + field}, "items": {"$push": "$$ROOT"}}},
        {"$unwind": "$items"},
        {"$match": {"$expr": {"$eq": ["$items." + field, "$max"]}}},
        {"$replaceRoot": {"newRoot": "$items"}},
    ]


def students_per_program():
    """Конвейер по groups: число студентов в каждой группе (поле n) и направление."""
    return [
        {"$lookup": {"from": "students", "localField": "_id", "foreignField": "group_id", "as": "st"}},
        {"$project": {"program_id": 1, "n": {"$size": "$st"}}},
    ]


# ---------------------------------------------------------------- Часть 1

def q_1_1(db, program="Информатика и вычислительная техника"):
    return run(db, "students", STUDENT_GROUP_PROGRAM + [
        {"$match": {"prog.name": program}},
        {"$sort": {"grp.name": 1, "last_name": 1, "first_name": 1, "middle_name": 1}},
        {"$project": {"_id": 0, "группа": "$grp.name", "фио": FULL_NAME,
                      "форма_обучения": {"$cond": ["$is_budget", "бюджет", "внебюджет"]}}},
    ])


def q_1_2(db, letter="А"):
    return run(db, "students", STUDENT_GROUP_PROGRAM + [
        {"$match": {"last_name": {"$regex": "^" + letter}}},
        {"$sort": {"last_name": 1, "first_name": 1}},
        {"$project": {"_id": 0, "фио": FULL_NAME, "группа": "$grp.name", "направление": "$prog.name"}},
    ])


def q_1_3(db):
    short = {"$concat": ["$last_name", " ", {"$substrCP": ["$first_name", 0, 1]}, ".",
                         {"$cond": [{"$gt": [{"$strLenCP": {"$ifNull": ["$middle_name", ""]}}, 0]},
                                    {"$concat": [{"$substrCP": ["$middle_name", 0, 1]}, "."]}, ""]}]}
    return run(db, "students", STUDENT_GROUP_PROGRAM + [
        {"$addFields": {"m": {"$month": "$birth_date"}, "d": {"$dayOfMonth": "$birth_date"}}},
        {"$sort": {"m": 1, "d": 1, "last_name": 1}},
        {"$project": {"_id": 0, "месяц": {"$arrayElemAt": [MONTHS_RU, {"$subtract": ["$m", 1]}]},
                      "день": "$d", "студент": short, "группа": "$grp.name", "направление": "$prog.name"}},
    ])


def age_expression(now):
    md_now = {"$add": [{"$multiply": [{"$month": "$$now"}, 100]}, {"$dayOfMonth": "$$now"}]}
    md_birth = {"$add": [{"$multiply": [{"$month": "$birth_date"}, 100]}, {"$dayOfMonth": "$birth_date"}]}
    return {"$let": {"vars": {"now": now}, "in": {"$subtract": [
        {"$subtract": [{"$year": "$$now"}, {"$year": "$birth_date"}]},
        {"$cond": [{"$lt": [md_now, md_birth]}, 1, 0]}]}}}


def q_1_4(db):
    return run(db, "students", [
        {"$sort": {"last_name": 1, "first_name": 1}},
        {"$project": {"_id": 0, "фио": FULL_NAME, "дата_рождения": "$birth_date",
                      "возраст": age_expression(datetime.now())}},
    ])


def q_1_5(db):
    month = datetime.now().month
    return run(db, "students", [
        {"$match": {"$expr": {"$eq": [{"$month": "$birth_date"}, month]}}},
        {"$lookup": {"from": "groups", "localField": "group_id", "foreignField": "_id", "as": "grp"}},
        {"$unwind": "$grp"},
        {"$sort": {"birth_date": 1}},
        {"$addFields": {"d": {"$dayOfMonth": "$birth_date"}}},
        {"$sort": {"d": 1, "last_name": 1}},
        {"$project": {"_id": 0, "фио": FULL_NAME, "дата_рождения": "$birth_date", "группа": "$grp.name"}},
    ])


def q_1_6(db):
    return run(db, "groups", students_per_program() + [
        {"$group": {"_id": "$program_id", "студентов": {"$sum": "$n"}}},
        {"$lookup": {"from": "programs", "localField": "_id", "foreignField": "_id", "as": "p"}},
        {"$unwind": "$p"},
        {"$sort": {"p.name": 1}},
        {"$project": {"_id": 0, "направление": "$p.name", "студентов": 1}},
    ])


def q_1_7(db):
    return run(db, "groups", [
        {"$lookup": {"from": "students", "localField": "_id", "foreignField": "group_id", "as": "st"}},
        {"$lookup": {"from": "programs", "localField": "program_id", "foreignField": "_id", "as": "p"}},
        {"$unwind": "$p"},
        {"$sort": {"name": 1}},
        {"$project": {
            "_id": 0, "группа": "$name", "номер_направления": "$p.code", "направление": "$p.name",
            "бюджет": {"$size": {"$filter": {"input": "$st", "cond": "$$this.is_budget"}}},
            "внебюджет": {"$size": {"$filter": {"input": "$st", "cond": {"$not": ["$$this.is_budget"]}}}}}},
    ])


# ---------------------------------------------------------------- Часть 2

def q_2_1(db):
    return run(db, "program_subjects", [
        {"$lookup": {"from": "subjects", "localField": "subject_id", "foreignField": "_id", "as": "sb"}},
        {"$unwind": "$sb"},
        {"$lookup": {"from": "teachers", "localField": "teacher_id", "foreignField": "_id", "as": "t"}},
        {"$unwind": "$t"},
        {"$lookup": {"from": "groups", "localField": "program_id", "foreignField": "program_id", "as": "g"}},
        {"$unwind": "$g"},
        {"$sort": {"sb.name": 1, "g.name": 1}},
        {"$project": {"_id": 0, "предмет": "$sb.name",
                      "преподаватель": {"$concat": ["$t.last_name", " ", "$t.first_name", " ", "$t.middle_name"]},
                      "группа": "$g.name"}},
    ])


def q_2_2(db):
    return run(db, "groups", students_per_program() + [
        {"$group": {"_id": "$program_id", "n": {"$sum": "$n"}}},
        {"$lookup": {"from": "program_subjects", "localField": "_id", "foreignField": "program_id", "as": "ps"}},
        {"$unwind": "$ps"},
        {"$group": {"_id": "$ps.subject_id", "студентов": {"$sum": "$n"}}},
    ] + only_max("студентов") + [
        {"$lookup": {"from": "subjects", "localField": "_id", "foreignField": "_id", "as": "sb"}},
        {"$unwind": "$sb"},
        {"$project": {"_id": 0, "предмет": "$sb.name", "студентов": 1}},
    ])


def q_2_3(db):
    return run(db, "program_subjects", [
        {"$group": {"_id": {"teacher_id": "$teacher_id", "program_id": "$program_id"}}},
        {"$lookup": {"from": "groups", "localField": "_id.program_id", "foreignField": "program_id", "as": "grp"}},
        {"$lookup": {
            "from": "students",
            "let": {"gids": "$grp._id"},
            "pipeline": [{"$match": {"$expr": {"$in": ["$group_id", "$$gids"]}}}, {"$count": "n"}],
            "as": "c"}},
        {"$group": {"_id": "$_id.teacher_id", "студентов": {"$sum": {"$ifNull": [{"$arrayElemAt": ["$c.n", 0]}, 0]}}}},
        {"$lookup": {"from": "teachers", "localField": "_id", "foreignField": "_id", "as": "t"}},
        {"$unwind": "$t"},
        {"$sort": {"студентов": -1, "t.last_name": 1}},
        {"$project": {"_id": 0,
                      "преподаватель": {"$concat": ["$t.last_name", " ", "$t.first_name", " ", "$t.middle_name"]},
                      "студентов": 1}},
    ])


def q_2_4(db):
    return run(db, "students", STUDENT_SUBJECTS + [
        {"$group": {"_id": "$subject_id", "студентов": {"$sum": 1},
                    "сдали": {"$sum": {"$cond": [NOT_PASSED, 0, 1]}}}},
        {"$lookup": {"from": "subjects", "localField": "_id", "foreignField": "_id", "as": "sb"}},
        {"$unwind": "$sb"},
        {"$sort": {"sb.name": 1}},
        {"$project": {"_id": 0, "предмет": "$sb.name", "студентов": 1, "сдали": 1,
                      "доля_сдавших_процент": {"$round": [{"$multiply": [100, {"$divide": ["$сдали", "$студентов"]}]}, 1]}}},
    ])


def q_2_5(db):
    return run(db, "grades", [
        {"$match": {"grade": {"$gte": 3}}},
        {"$group": {"_id": "$subject_id", "avg": {"$avg": "$grade"}}},
        {"$lookup": {"from": "subjects", "localField": "_id", "foreignField": "_id", "as": "sb"}},
        {"$unwind": "$sb"},
        {"$sort": {"sb.name": 1}},
        {"$project": {"_id": 0, "предмет": "$sb.name", "средняя_оценка": {"$round": ["$avg", 2]}}},
    ])


def q_2_6(db):
    return run(db, "students", STUDENT_SUBJECTS + [
        {"$group": {"_id": "$group_id", "группа": {"$first": "$group_name"},
                    "средняя": {"$avg": {"$ifNull": ["$grade", 2]}}}},
        {"$project": {"_id": 0, "группа": 1, "средняя": {"$round": ["$средняя", 3]}}},
    ] + only_max("средняя"))


def q_2_7(db):
    return run(db, "students", STUDENT_SUBJECTS + [
        {"$group": {"_id": "$student_id", "фио": {"$first": FULL_NAME}, "группа": {"$first": "$group_name"},
                    "не_пять": {"$sum": {"$cond": [{"$eq": ["$grade", 5]}, 0, 1]}}}},
        {"$match": {"не_пять": 0}},
        {"$sort": {"группа": 1, "фио": 1}},
        {"$project": {"_id": 0, "фио": 1, "группа": 1}},
    ])


def q_2_8(db):
    return run(db, "students", STUDENT_SUBJECTS + [
        {"$group": {"_id": "$student_id", "фио": {"$first": FULL_NAME}, "группа": {"$first": "$group_name"},
                    "несдано": {"$sum": {"$cond": [NOT_PASSED, 1, 0]}}}},
        {"$match": {"несдано": {"$gte": 2}}},
        {"$sort": {"несдано": -1, "фио": 1}},
        {"$project": {"_id": 0, "фио": 1, "группа": 1, "несдано": 1}},
    ])


# ---------------------------------------------------------------- Часть 3

def subject_id_by_name(db, name):
    doc = db.subjects.find_one({"name": name})
    return doc["_id"] if doc else None


def attendance_by_subject(db, subject, present):
    subject_id = subject_id_by_name(db, subject)
    return run(db, "attendance", [
        {"$match": {"present": present}},
        {"$lookup": {"from": "lessons", "localField": "lesson_id", "foreignField": "_id", "as": "l"}},
        {"$unwind": "$l"},
        {"$match": {"l.subject_id": subject_id}},
        {"$group": {"_id": "$student_id", "количество": {"$sum": 1}}},
        {"$lookup": {"from": "students", "localField": "_id", "foreignField": "_id", "as": "s"}},
        {"$unwind": "$s"},
        {"$lookup": {"from": "groups", "localField": "s.group_id", "foreignField": "_id", "as": "g"}},
        {"$unwind": "$g"},
        {"$sort": {"g.name": 1, "s.last_name": 1, "s.first_name": 1}},
        {"$project": {"_id": 0, "студент": {"$concat": ["$s.last_name", " ", "$s.first_name"]},
                      "группа": "$g.name", "количество": 1}},
    ])


def q_3_1(db, subject="Математика"):
    return attendance_by_subject(db, subject, True)


def q_3_2(db, subject="Математика"):
    return attendance_by_subject(db, subject, False)


def q_3_3(db, teacher="Иванов"):
    teacher_doc = db.teachers.find_one({"last_name": teacher})
    teacher_id = teacher_doc["_id"] if teacher_doc else None
    return run(db, "lessons", [
        {"$match": {"teacher_id": teacher_id}},
        {"$lookup": {"from": "attendance", "localField": "_id", "foreignField": "lesson_id", "as": "att"}},
        {"$lookup": {"from": "subjects", "localField": "subject_id", "foreignField": "_id", "as": "sb"}},
        {"$unwind": "$sb"},
        {"$lookup": {"from": "groups", "localField": "group_id", "foreignField": "_id", "as": "g"}},
        {"$unwind": "$g"},
        {"$sort": {"lesson_date": 1, "class_time_id": 1}},
        {"$project": {"_id": 0, "дата": "$lesson_date", "пара": "$class_time_id", "предмет": "$sb.name",
                      "группа": "$g.name",
                      "присутствовало": {"$size": {"$filter": {"input": "$att", "cond": "$$this.present"}}}}},
    ])


def q_3_4(db):
    return run(db, "attendance", [
        {"$match": {"present": True}},
        {"$lookup": {"from": "lessons", "localField": "lesson_id", "foreignField": "_id", "as": "l"}},
        {"$unwind": "$l"},
        {"$lookup": {"from": "class_times", "localField": "l.class_time_id", "foreignField": "_id", "as": "ct"}},
        {"$unwind": "$ct"},
        {"$group": {"_id": {"student_id": "$student_id", "subject_id": "$l.subject_id"},
                    "минут": {"$sum": "$ct.duration_minutes"}}},
        {"$lookup": {"from": "students", "localField": "_id.student_id", "foreignField": "_id", "as": "s"}},
        {"$unwind": "$s"},
        {"$lookup": {"from": "subjects", "localField": "_id.subject_id", "foreignField": "_id", "as": "sb"}},
        {"$unwind": "$sb"},
        {"$sort": {"s.last_name": 1, "s.first_name": 1, "sb.name": 1}},
        {"$project": {"_id": 0, "студент": {"$concat": ["$s.last_name", " ", "$s.first_name"]},
                      "предмет": "$sb.name", "минут": 1,
                      "часов": {"$round": [{"$divide": ["$минут", 60]}, 2]}}},
    ])
