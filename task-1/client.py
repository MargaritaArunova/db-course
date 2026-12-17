"""Демонстрационный клиент задания 1: выбор и выполнение запроса из queries.sql через меню."""
import os
import re
import sys

import psycopg2

QUERIES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "queries.sql")

TITLES = {
    "1.1": "Списки групп по направлению",
    "1.2": "Студенты с фамилией на букву А",
    "1.3": "Список для поздравления по месяцам",
    "1.4": "Студенты с возрастом",
    "1.5": "Дни рождения в текущем месяце",
    "1.6": "Количество студентов по направлениям",
    "1.7": "Бюджетные и внебюджетные места по группам",
    "2.1": "Группы по предметам с преподавателем",
    "2.2": "Дисциплина с максимумом студентов",
    "2.3": "Студенты у каждого преподавателя",
    "2.4": "Доля сдавших по дисциплинам",
    "2.5": "Средняя оценка по предметам",
    "2.6": "Группа с максимальной средней оценкой",
    "2.7": "Отличники без несданных предметов",
    "2.8": "Кандидаты на отчисление",
    "3.1": "Посещённые занятия по предмету",
    "3.2": "Пропущенные занятия по предмету",
    "3.3": "Студенты на занятиях преподавателя",
    "3.4": "Время изучения предметов по студентам",
}


def connect():
    return psycopg2.connect(
        host=os.environ.get("PGHOST", "localhost"),
        port=os.environ.get("PGPORT", "5432"),
        dbname=os.environ.get("PGDATABASE", "university"),
        user=os.environ.get("PGUSER", "postgres"),
        password=os.environ.get("PGPASSWORD", ""),
    )


def load_queries(path):
    """Разбирает queries.sql: запрос начинается с комментария вида '-- N.M ...' и идёт до ';'."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    queries = {}
    pattern = re.compile(r"^-- (\d\.\d) [^\n]*\n(.*?;)\s*$", re.S | re.M)
    for block in re.split(r"(?m)^(?=-- \d\.\d )", text):
        m = pattern.match(block.strip() + "\n")
        if m:
            queries[m.group(1)] = m.group(2).strip()
    return queries


def print_table(columns, rows, limit=60):
    if not rows:
        print("(нет строк)")
        return
    shown = rows[:limit]
    widths = [len(c) for c in columns]
    for row in shown:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(str(value)))
    line = " | ".join(c.ljust(widths[i]) for i, c in enumerate(columns))
    print(line)
    print("-+-".join("-" * w for w in widths))
    for row in shown:
        print(" | ".join(str(v).ljust(widths[i]) for i, v in enumerate(row)))
    if len(rows) > limit:
        print("... показано %d из %d строк" % (limit, len(rows)))
    else:
        print("Строк: %d" % len(rows))


def run_query(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        print_table([d[0] for d in cur.description], cur.fetchall())
    conn.rollback()


def menu(queries):
    print("\nЗапросы:")
    for key in sorted(queries):
        print("  %s  %s" % (key, TITLES.get(key, "")))
    print("  q    выход")


def main():
    queries = load_queries(QUERIES_FILE)
    if not queries:
        sys.exit("Не удалось прочитать запросы из " + QUERIES_FILE)
    try:
        conn = connect()
    except psycopg2.Error as e:
        sys.exit("Ошибка подключения: %s" % e)
    try:
        while True:
            menu(queries)
            choice = input("Выберите запрос (например 1.3): ").strip().lower()
            if choice in ("q", "exit", "quit"):
                break
            if choice not in queries:
                print("Неизвестный пункт.")
                continue
            print("\n" + TITLES.get(choice, "") + "\n")
            try:
                run_query(conn, queries[choice])
            except psycopg2.Error as e:
                conn.rollback()
                print("Ошибка выполнения: %s" % e)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
