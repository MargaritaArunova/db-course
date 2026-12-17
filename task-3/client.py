"""
Демонстрационный клиент для задания 3 по распределённым базам данных.
Параметры подключения к PostgreSQL задаются через переменные окружения.
"""

import os
import sys
from decimal import Decimal

try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    print("Установите psycopg2: pip install psycopg2-binary")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Подключение к БД
# ---------------------------------------------------------------------------

def get_connection():
    """Создаёт подключение к PostgreSQL через переменные окружения."""
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "university"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", ""),
    )


# ---------------------------------------------------------------------------
# Вспомогательные функции вывода
# ---------------------------------------------------------------------------

def print_table(rows, headers):
    """Выводит список кортежей в виде таблицы с заголовками."""
    if not rows:
        print("  (нет данных)")
        return
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell) if cell is not None else "NULL"))
    fmt = "  " + "  ".join(f"{{:<{w}}}" for w in col_widths)
    sep = "  " + "  ".join("-" * w for w in col_widths)
    print(fmt.format(*headers))
    print(sep)
    for row in rows:
        print(fmt.format(*[str(c) if c is not None else "NULL" for c in row]))


def ask_int(prompt, default=None):
    """Запрашивает целочисленный ввод с опциональным значением по умолчанию."""
    suffix = f" [{default}]" if default is not None else ""
    while True:
        raw = input(f"{prompt}{suffix}: ").strip()
        if raw == "" and default is not None:
            return default
        try:
            return int(raw)
        except ValueError:
            print("  Введите целое число.")


def ask_str(prompt, default=None):
    """Запрашивает строковый ввод с опциональным значением по умолчанию."""
    suffix = f" [{default}]" if default is not None else ""
    raw = input(f"{prompt}{suffix}: ").strip()
    return raw if raw else default


# ---------------------------------------------------------------------------
# Получение списков для выбора
# ---------------------------------------------------------------------------

def list_groups(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id, name FROM groups ORDER BY id")
        return cur.fetchall()


def list_subjects(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id, name FROM subjects ORDER BY id")
        return cur.fetchall()


def list_programs(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id, name FROM programs ORDER BY id")
        return cur.fetchall()


def list_teachers(conn):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, last_name || ' ' || first_name FROM teachers ORDER BY id"
        )
        return cur.fetchall()


def list_students(conn, group_id=None):
    with conn.cursor() as cur:
        if group_id:
            cur.execute(
                "SELECT id, last_name || ' ' || first_name FROM students "
                "WHERE group_id = %s ORDER BY last_name",
                (group_id,),
            )
        else:
            cur.execute(
                "SELECT id, last_name || ' ' || first_name FROM students ORDER BY last_name LIMIT 50"
            )
        return cur.fetchall()


def choose_from_list(label, items):
    """Выводит пронумерованный список и возвращает id выбранного элемента."""
    if not items:
        print(f"  Нет доступных {label}.")
        return None
    print(f"\nДоступные {label}:")
    for item in items:
        print(f"  {item[0]}: {item[1]}")
    return ask_int(f"Введите id {label}")


# ---------------------------------------------------------------------------
# Пункты меню: функции
# ---------------------------------------------------------------------------

def demo_avg_grade_subject_group(conn):
    print("\n--- Средняя оценка по предмету для группы ---")
    subject_id = choose_from_list("предметы", list_subjects(conn))
    group_id   = choose_from_list("группы", list_groups(conn))
    if subject_id is None or group_id is None:
        return
    with conn.cursor() as cur:
        cur.execute(
            "SELECT get_avg_grade_by_subject_group(%s, %s)", (subject_id, group_id)
        )
        result = cur.fetchone()[0]
    print(f"\n  Средняя оценка: {result}")


def demo_avg_grade_subject_program(conn):
    print("\n--- Средняя оценка по предмету для направления ---")
    subject_id  = choose_from_list("предметы", list_subjects(conn))
    program_id  = choose_from_list("направления", list_programs(conn))
    if subject_id is None or program_id is None:
        return
    with conn.cursor() as cur:
        cur.execute(
            "SELECT get_avg_grade_by_subject_program(%s, %s)", (subject_id, program_id)
        )
        result = cur.fetchone()[0]
    print(f"\n  Средняя оценка: {result}")


def demo_excellent_students(conn):
    print("\n--- Количество отличников в группе ---")
    group_id = choose_from_list("группы", list_groups(conn))
    if group_id is None:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT get_excellent_students_count(%s)", (group_id,))
        result = cur.fetchone()[0]
    print(f"\n  Количество отличников: {result}")


def demo_has_failed_exams(conn):
    print("\n--- Проверка наличия несданных экзаменов ---")
    student_id = choose_from_list("студенты", list_students(conn))
    if student_id is None:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT has_failed_exams(%s)", (student_id,))
        result = cur.fetchone()[0]
    status = "Да, есть несданные экзамены" if result else "Нет, все предметы сданы"
    print(f"\n  Результат: {status}")


def demo_missed_lessons_student(conn):
    print("\n--- Пропущенные занятия студента ---")
    student_id = choose_from_list("студенты", list_students(conn))
    if student_id is None:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT get_missed_lessons_student(%s)", (student_id,))
        result = cur.fetchone()[0]
    print(f"\n  Пропущено занятий: {result}")


def demo_missed_lessons_group(conn):
    print("\n--- Пропущенные занятия группы ---")
    group_id = choose_from_list("группы", list_groups(conn))
    if group_id is None:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT get_missed_lessons_group(%s)", (group_id,))
        result = cur.fetchone()[0]
    print(f"\n  Суммарно пропущено занятий: {result}")


def demo_missed_lessons_program(conn):
    print("\n--- Пропущенные занятия направления ---")
    program_id = choose_from_list("направления", list_programs(conn))
    if program_id is None:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT get_missed_lessons_program(%s)", (program_id,))
        result = cur.fetchone()[0]
    print(f"\n  Суммарно пропущено занятий: {result}")


def demo_missed_lessons_teacher(conn):
    print("\n--- Пропущенные занятия у преподавателя ---")
    teacher_id = choose_from_list("преподаватели", list_teachers(conn))
    if teacher_id is None:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT get_missed_lessons_teacher(%s)", (teacher_id,))
        result = cur.fetchone()[0]
    print(f"\n  Суммарно пропущено занятий: {result}")


# ---------------------------------------------------------------------------
# Пункты меню: триггеры
# ---------------------------------------------------------------------------

def demo_trigger_validate_grade(conn):
    print("\n--- Триггер: проверка корректности оценки ---")
    print("Попытка вставить оценку 6 (недопустимо)...")
    with conn.cursor() as cur:
        cur.execute(
            "SELECT s.id, gr.program_id FROM students s "
            "JOIN groups gr ON gr.id = s.group_id ORDER BY s.id LIMIT 1"
        )
        row = cur.fetchone()
        if row is None:
            print("  Нет студентов в БД.")
            return
        student_id, program_id = row
        cur.execute(
            "SELECT subject_id FROM program_subjects WHERE program_id = %s LIMIT 1",
            (program_id,),
        )
        subj = cur.fetchone()
        if subj is None:
            print("  Нет предметов для направления.")
            return
        subject_id = subj[0]
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO grades (student_id, subject_id, grade) VALUES (%s, %s, 6)",
                (student_id, subject_id),
            )
        conn.commit()
        print("  ОШИБКА: оценка 6 должна была быть отклонена.")
    except psycopg2.errors.RaiseException as e:
        conn.rollback()
        print(f"  Триггер сработал корректно:\n  {e.pgerror.strip()}")


def demo_trigger_validate_teacher(conn):
    print("\n--- Триггер: проверка преподавателя ---")
    with conn.cursor() as cur:
        cur.execute(
            "SELECT s.id, s.group_id, gr.program_id FROM students s "
            "JOIN groups gr ON gr.id = s.group_id ORDER BY s.id LIMIT 1"
        )
        row = cur.fetchone()
        if row is None:
            print("  Нет студентов в БД.")
            return
        student_id, group_id, program_id = row
        cur.execute(
            "SELECT subject_id, teacher_id FROM program_subjects "
            "WHERE program_id = %s LIMIT 1", (program_id,)
        )
        ps = cur.fetchone()
        if ps is None:
            print("  Нет предметов для направления.")
            return
        subject_id, correct_teacher = ps
        cur.execute(
            "SELECT id FROM teachers WHERE id != %s LIMIT 1", (correct_teacher,)
        )
        bad = cur.fetchone()
        if bad is None:
            print("  Только один преподаватель в БД, проверка невозможна.")
            return
        bad_teacher = bad[0]

    print(f"  Студент {student_id}, предмет {subject_id}, преподаватель {bad_teacher} (не ведёт этот предмет)...")
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO grades (student_id, subject_id, grade, teacher_id) "
                "VALUES (%s, %s, 4, %s) "
                "ON CONFLICT (student_id, subject_id) DO UPDATE "
                "SET grade = 4, teacher_id = %s",
                (student_id, subject_id, bad_teacher, bad_teacher),
            )
        conn.commit()
        print("  ОШИБКА: проверка должна была сработать.")
    except psycopg2.errors.RaiseException as e:
        conn.rollback()
        print(f"  Триггер сработал корректно:\n  {e.pgerror.strip()}")


def demo_aggregation_tables(conn):
    print("\n--- Триггеры агрегации: просмотр обновлённых таблиц ---")
    with conn.cursor() as cur:
        print("\n  group_subject_avg (последние 10 обновлений):")
        cur.execute(
            "SELECT group_id, subject_id, avg_grade, updated_at "
            "FROM group_subject_avg ORDER BY updated_at DESC LIMIT 10"
        )
        print_table(cur.fetchall(), ["group_id", "subject_id", "avg_grade", "updated_at"])

        print("\n  group_avg (последние 10 обновлений):")
        cur.execute(
            "SELECT group_id, avg_grade, updated_at "
            "FROM group_avg ORDER BY updated_at DESC LIMIT 10"
        )
        print_table(cur.fetchall(), ["group_id", "avg_grade", "updated_at"])

        print("\n  subject_avg (последние 10 обновлений):")
        cur.execute(
            "SELECT subject_id, avg_grade, updated_at "
            "FROM subject_avg ORDER BY updated_at DESC LIMIT 10"
        )
        print_table(cur.fetchall(), ["subject_id", "avg_grade", "updated_at"])


def demo_insert_grade_trigger(conn):
    print("\n--- Вставка оценки с проверкой обновления агрегатов ---")
    group_id   = choose_from_list("группы", list_groups(conn))
    if group_id is None:
        return
    student_id = choose_from_list("студенты", list_students(conn, group_id))
    if student_id is None:
        return
    subject_id = choose_from_list("предметы", list_subjects(conn))
    if subject_id is None:
        return
    grade = ask_int("Оценка (2/3/4/5)")

    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO grades (student_id, subject_id, grade) VALUES (%s, %s, %s) "
                "ON CONFLICT (student_id, subject_id) DO UPDATE SET grade = EXCLUDED.grade",
                (student_id, subject_id, grade),
            )
        conn.commit()
        print("  Оценка сохранена. Агрегаты обновлены триггерами.")
    except psycopg2.Error as e:
        conn.rollback()
        print(f"  Ошибка: {e.pgerror.strip() if e.pgerror else e}")

    demo_aggregation_tables(conn)


# ---------------------------------------------------------------------------
# Пункты меню: EAV
# ---------------------------------------------------------------------------

def demo_eav_param_avg(conn):
    print("\n--- EAV: среднее числового параметра ---")
    group_id   = choose_from_list("группы", list_groups(conn))
    if group_id is None:
        return
    with conn.cursor() as cur:
        cur.execute(
            "SELECT param_name FROM group_param_def "
            "WHERE group_id = %s AND param_type = 'numeric' ORDER BY param_name",
            (group_id,),
        )
        params = [r[0] for r in cur.fetchall()]
    if not params:
        print("  Нет числовых параметров для этой группы.")
        return
    print("  Доступные параметры:", ", ".join(params))
    param_name = ask_str("Имя параметра")
    with conn.cursor() as cur:
        cur.execute("SELECT get_param_avg(%s, %s)", (group_id, param_name))
        result = cur.fetchone()[0]
    print(f"  Среднее значение '{param_name}': {result}")


def demo_eav_param_sum(conn):
    print("\n--- EAV: сумма числового параметра ---")
    group_id   = choose_from_list("группы", list_groups(conn))
    if group_id is None:
        return
    with conn.cursor() as cur:
        cur.execute(
            "SELECT param_name FROM group_param_def "
            "WHERE group_id = %s AND param_type = 'numeric' ORDER BY param_name",
            (group_id,),
        )
        params = [r[0] for r in cur.fetchall()]
    if not params:
        print("  Нет числовых параметров для этой группы.")
        return
    print("  Доступные параметры:", ", ".join(params))
    param_name = ask_str("Имя параметра")
    with conn.cursor() as cur:
        cur.execute("SELECT get_param_sum(%s, %s)", (group_id, param_name))
        result = cur.fetchone()[0]
    print(f"  Суммарное значение '{param_name}': {result}")


def demo_eav_search_text(conn):
    print("\n--- EAV: текстовый поиск по параметрам ---")
    term = ask_str("Поисковая строка")
    if not term:
        print("  Пустая строка, поиск отменён.")
        return

    raw_group = input("  Ограничить поиск группой? Введите group_id или Enter для пропуска: ").strip()
    group_id  = int(raw_group) if raw_group.isdigit() else None

    raw_stud  = input("  Ограничить поиск студентом? Введите student_id или Enter для пропуска: ").strip()
    student_id = int(raw_stud) if raw_stud.isdigit() else None

    with conn.cursor() as cur:
        cur.execute(
            "SELECT student_id, group_id, param_name, value "
            "FROM search_text_param(%s, %s, %s)",
            (term, group_id, student_id),
        )
        rows = cur.fetchall()

    print(f"\n  Найдено записей: {len(rows)}")
    print_table(rows, ["student_id", "group_id", "param_name", "value"])


def demo_eav_all_params(conn):
    print("\n--- EAV: все параметры групп ---")
    with conn.cursor() as cur:
        cur.execute(
            "SELECT gr.name, gpd.param_name, gpd.param_type "
            "FROM group_param_def gpd "
            "JOIN groups gr ON gr.id = gpd.group_id "
            "ORDER BY gr.id, gpd.param_name"
        )
        rows = cur.fetchall()
    print_table(rows, ["Группа", "Параметр", "Тип"])


# ---------------------------------------------------------------------------
# Главное меню
# ---------------------------------------------------------------------------

MENU_ITEMS = [
    # Функции
    ("1",  "Средняя оценка по предмету для группы",         demo_avg_grade_subject_group),
    ("2",  "Средняя оценка по предмету для направления",    demo_avg_grade_subject_program),
    ("3",  "Количество отличников в группе",                demo_excellent_students),
    ("4",  "Есть ли несданные экзамены у студента",         demo_has_failed_exams),
    ("5",  "Пропущенные занятия: студент",                  demo_missed_lessons_student),
    ("6",  "Пропущенные занятия: группа",                   demo_missed_lessons_group),
    ("7",  "Пропущенные занятия: направление",              demo_missed_lessons_program),
    ("8",  "Пропущенные занятия: преподаватель",            demo_missed_lessons_teacher),
    # Триггеры
    ("9",  "Триггер: некорректная оценка (проверка)",       demo_trigger_validate_grade),
    ("10", "Триггер: неверный преподаватель (проверка)",    demo_trigger_validate_teacher),
    ("11", "Вставить оценку и проверить агрегаты",          demo_insert_grade_trigger),
    ("12", "Просмотр агрегатных таблиц",                    demo_aggregation_tables),
    # EAV
    ("13", "EAV: среднее числового параметра",              demo_eav_param_avg),
    ("14", "EAV: сумма числового параметра",                demo_eav_param_sum),
    ("15", "EAV: текстовый поиск",                          demo_eav_search_text),
    ("16", "EAV: все параметры групп",                      demo_eav_all_params),
    ("0",  "Выход",                                         None),
]


def print_menu():
    print("\n" + "=" * 55)
    print("  Задание 3: Хранимые функции, триггеры, EAV")
    print("=" * 55)
    for key, label, _ in MENU_ITEMS:
        print(f"  {key:>3}. {label}")
    print("=" * 55)


def main():
    print("Подключение к PostgreSQL...")
    try:
        conn = get_connection()
        print("Подключение установлено.")
    except psycopg2.OperationalError as e:
        print(f"Ошибка подключения: {e}")
        print(
            "Установите переменные окружения: "
            "DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD"
        )
        sys.exit(1)

    dispatch = {key: fn for key, _, fn in MENU_ITEMS if fn is not None}

    while True:
        print_menu()
        choice = input("Выберите пункт: ").strip()
        if choice == "0":
            print("Выход.")
            break
        fn = dispatch.get(choice)
        if fn is None:
            print("  Неверный выбор.")
            continue
        try:
            fn(conn)
        except psycopg2.Error as e:
            conn.rollback()
            print(f"  Ошибка БД: {e.pgerror.strip() if e.pgerror else e}")
        except KeyboardInterrupt:
            print("\n  Прервано.")

    conn.close()


if __name__ == "__main__":
    main()
