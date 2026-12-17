"""Демонстрационный клиент задания 2: выбор и выполнение запроса MongoDB через меню."""
import os
import sys

from pymongo import MongoClient
from pymongo.errors import PyMongoError

import queries

MENU = [
    ("1.1", "Списки групп по направлению", queries.q_1_1),
    ("1.2", "Студенты с фамилией на букву А", queries.q_1_2),
    ("1.3", "Список для поздравления по месяцам", queries.q_1_3),
    ("1.4", "Студенты с возрастом", queries.q_1_4),
    ("1.5", "Дни рождения в текущем месяце", queries.q_1_5),
    ("1.6", "Количество студентов по направлениям", queries.q_1_6),
    ("1.7", "Бюджетные и внебюджетные места по группам", queries.q_1_7),
    ("2.1", "Группы по предметам с преподавателем", queries.q_2_1),
    ("2.2", "Дисциплина с максимумом студентов", queries.q_2_2),
    ("2.3", "Студенты у каждого преподавателя", queries.q_2_3),
    ("2.4", "Доля сдавших по дисциплинам", queries.q_2_4),
    ("2.5", "Средняя оценка по предметам", queries.q_2_5),
    ("2.6", "Группа с максимальной средней оценкой", queries.q_2_6),
    ("2.7", "Отличники без несданных предметов", queries.q_2_7),
    ("2.8", "Кандидаты на отчисление", queries.q_2_8),
    ("3.1", "Посещённые занятия по предмету", queries.q_3_1),
    ("3.2", "Пропущенные занятия по предмету", queries.q_3_2),
    ("3.3", "Студенты на занятиях преподавателя", queries.q_3_3),
    ("3.4", "Время изучения предметов по студентам", queries.q_3_4),
]
ACTIONS = {key: (title, func) for key, title, func in MENU}

# Запросы, у которых есть изменяемый параметр: (подсказка, значение по умолчанию).
PARAMS = {
    "1.1": ("Название направления", "Информатика и вычислительная техника"),
    "1.2": ("Первая буква фамилии", "А"),
    "3.1": ("Предмет", "Математика"),
    "3.2": ("Предмет", "Математика"),
    "3.3": ("Фамилия преподавателя", "Иванов"),
}


def fmt(value):
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    return str(value)


def print_table(rows, limit=60):
    if not rows:
        print("(нет строк)")
        return
    columns = list(rows[0].keys())
    shown = rows[:limit]
    widths = [max(len(c), *(len(fmt(r.get(c, ""))) for r in shown)) for c in columns]
    print(" | ".join(c.ljust(w) for c, w in zip(columns, widths)))
    print("-+-".join("-" * w for w in widths))
    for r in shown:
        print(" | ".join(fmt(r.get(c, "")).ljust(w) for c, w in zip(columns, widths)))
    if len(rows) > limit:
        print("... показано %d из %d строк" % (limit, len(rows)))
    else:
        print("Строк: %d" % len(rows))


def main():
    uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
    name = os.environ.get("MONGO_DB", "university")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
    except PyMongoError as e:
        sys.exit("Ошибка подключения: %s" % e)
    db = client[name]
    try:
        while True:
            print("\nЗапросы:")
            for key, title, _ in MENU:
                print("  %s  %s" % (key, title))
            print("  q    выход")
            choice = input("Выберите запрос (например 1.3): ").strip().lower()
            if choice in ("q", "exit", "quit"):
                break
            if choice not in ACTIONS:
                print("Неизвестный пункт.")
                continue
            title, func = ACTIONS[choice]
            args = []
            if choice in PARAMS:
                hint, default = PARAMS[choice]
                value = input("%s [%s]: " % (hint, default)).strip() or default
                args.append(value)
            print("\n" + title + "\n")
            try:
                print_table(func(db, *args))
            except PyMongoError as e:
                print("Ошибка выполнения: %s" % e)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        client.close()


if __name__ == "__main__":
    main()
