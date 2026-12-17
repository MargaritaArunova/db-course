"""Демонстрационный клиент распределённой базы llm-proxy: две площадки и аналитический центр.
Режим --demo выполняет весь сценарий без ввода; без аргументов запускается меню."""
import hashlib
import os
import sys
import time
from datetime import date, timedelta

import psycopg2
from psycopg2 import errors

NODES = {
    "site_a": {"port": int(os.environ.get("SITE_A_PORT", "5451")), "role": "объект / писатель"},
    "site_b": {"port": int(os.environ.get("SITE_B_PORT", "5452")), "role": "объект / писатель"},
    "center": {"port": int(os.environ.get("CENTER_PORT", "5453")), "role": "центр / читатель"},
}
HOST = os.environ.get("PGHOST", "127.0.0.1")
DB = os.environ.get("PGDATABASE", "llmproxy")
USER = os.environ.get("PGUSER", "postgres")
PASSWORD = os.environ.get("PGPASSWORD", "")
ANALYST_USER = os.environ.get("ANALYST_USER", "analyst_ro")
ANALYST_PASSWORD = os.environ.get("ANALYST_PASSWORD", "analyst_ro_pass")


class NodeDown(Exception):
    """Узел недоступен: клиент сообщает об этом и продолжает работу с остальными."""


def connect(node, user=None, password=None):
    try:
        return psycopg2.connect(host=HOST, port=NODES[node]["port"], dbname=DB,
                                user=user or USER, password=password if user else PASSWORD,
                                connect_timeout=3)
    except psycopg2.OperationalError as e:
        raise NodeDown("узел %s недоступен: %s" % (node, str(e).strip().splitlines()[0])) from e


def run(node, sql, params=None, fetch=True, user=None, password=None):
    """Выполняет запрос на узле в одной транзакции; печатает, куда ушла операция."""
    conn = connect(node, user, password)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall() if fetch and cur.description else cur.rowcount
    except psycopg2.OperationalError as e:
        raise NodeDown("узел %s оборвал соединение: %s" % (node, str(e).strip().splitlines()[0])) from e
    finally:
        conn.close()


def say(node, action):
    print("  [%s | %s] %s" % (node, NODES[node]["role"], action))


def table(columns, rows, limit=15):
    if not rows:
        print("  (нет строк)")
        return
    shown = rows[:limit]
    widths = [max(len(c), *(len(str(r[i])) for r in shown)) for i, c in enumerate(columns)]
    print("  " + " | ".join(c.ljust(w) for c, w in zip(columns, widths)))
    print("  " + "-+-".join("-" * w for w in widths))
    for r in shown:
        print("  " + " | ".join(str(v).ljust(w) for v, w in zip(r, widths)))
    if len(rows) > limit:
        print("  ... показано %d из %d" % (limit, len(rows)))


def guarded(func, *args):
    """Выполняет действие; отказ узла и отказ СУБД по критерию превращаются в понятное сообщение."""
    try:
        return func(*args)
    except NodeDown as e:
        print("  ОТКАЗ УЗЛА: %s" % e)
    except (errors.CheckViolation, errors.RaiseException, errors.ForeignKeyViolation,
            errors.InsufficientPrivilege, errors.UniqueViolation, errors.UndefinedTable) as e:
        print("  ОТКАЗ ОПЕРАЦИИ (%s): %s" % (type(e).__name__, str(e).strip().splitlines()[0]))
    return None


# ------------------------------------------------------------ состояние узлов

def nodes_state():
    print("Состояние узлов")
    for node in NODES:
        try:
            rec, = run(node, "SELECT pg_is_in_recovery()")[0]
            print("  %-7s %-18s порт %d: доступен, реплика-приёмник: %s" % (node, NODES[node]["role"], NODES[node]["port"], rec))
        except NodeDown as e:
            print("  %-7s %-18s порт %d: НЕДОСТУПЕН (%s)" % (node, NODES[node]["role"], NODES[node]["port"], e))
    for node in ("site_a", "site_b"):
        try:
            rows = run(node, "SELECT slot_name, active, pg_wal_lsn_diff(pg_current_wal_lsn(), confirmed_flush_lsn)::bigint "
                             "FROM pg_replication_slots")
            for slot, active, lag in rows:
                print("  слот %-20s на %s: активен=%s, не подтверждено центром %s байт" % (slot, node, active, lag))
        except NodeDown:
            pass
    try:
        rows = run("center", "SELECT site_id, last_built_at, COALESCE(age::text, '-'), is_stale FROM profile_freshness ORDER BY 1",
                   user=ANALYST_USER, password=ANALYST_PASSWORD)
        say("center", "свежесть витрины, чтение под ролью аналитика")
        table(["площадка", "последняя сборка", "возраст", "устарела"], rows)
    except NodeDown as e:
        print("  Центр недоступен: свежесть витрины неизвестна (%s)" % e)


# ------------------------------------------------------------ CRUD учётных записей

def token_hash(site, login):
    return hashlib.sha256(("demo-token-%s-%s" % (site, login)).encode()).hexdigest()


def account_create(site, login, role="developer", site_value=None):
    say(site, "INSERT accounts (%s, %s)" % (login, role))
    run(site, "INSERT INTO accounts (site_id, login, role, token_hash) VALUES (%s, %s, %s, %s)",
        (site_value or site, login, role, token_hash(site, login)), fetch=False)
    print("  создана учётная запись %s на %s" % (login, site))


def account_list(site):
    say(site, "SELECT accounts (читается с узла-владельца)")
    rows = run(site, "SELECT id, login, role, is_active FROM accounts ORDER BY id")
    table(["id", "login", "role", "активна"], rows)


def account_update(site, login, is_active):
    say(site, "UPDATE accounts SET is_active=%s WHERE login=%s" % (is_active, login))
    n = run(site, "UPDATE accounts SET is_active = %s WHERE login = %s", (is_active, login), fetch=False)
    print("  изменено строк: %d" % n)


def account_delete(site, login):
    say(site, "DELETE accounts WHERE login=%s" % login)
    n = run(site, "DELETE FROM accounts WHERE login = %s", (login,), fetch=False)
    print("  удалено строк: %d" % n)


# ------------------------------------------------------------ запросы и сценарии

UPSTREAM = {"ok": ("completed", None), "timeout": ("failed", "upstream_timeout"), "5xx": ("failed", "upstream_5xx")}


def proxy_request(site, login, model, outcome):
    """Сценарий 1: строка pending создаётся до вызова upstream, затем переводится в completed или failed."""
    acc = run(site, "SELECT id FROM accounts WHERE login = %s AND is_active", (login,))
    if not acc:
        print("  отказ: учётная запись %s не найдена или неактивна на %s" % (login, site))
        return None
    say(site, "INSERT llm_requests (pending) до вызова upstream")
    rid, created = run(site, "INSERT INTO llm_requests (account_id, model, status) VALUES (%s, %s, 'pending') RETURNING id, created_at",
                       (acc[0][0], model))[0]
    print("  запрос %d создан в состоянии pending" % rid)
    started = time.time()
    time.sleep(0.05)
    latency = int((time.time() - started) * 1000)
    status, err = UPSTREAM[outcome]
    say(site, "UPDATE llm_requests: pending -> %s" % status)
    if status == "completed":
        run(site, "UPDATE llm_requests SET status='completed', prompt_tokens=%s, completion_tokens=%s, latency_ms=%s "
                  "WHERE id=%s AND created_at=%s", (420, 180, latency, rid, created), fetch=False)
    else:
        run(site, "UPDATE llm_requests SET status='failed', error_code=%s, latency_ms=%s WHERE id=%s AND created_at=%s",
            (err, latency, rid, created), fetch=False)
    print("  запрос %d завершён: %s%s" % (rid, status, " (%s)" % err if err else ""))
    return rid, created


def requests_list(site, login=None, limit=8):
    say(site, "SELECT llm_requests (построчные метаданные существуют только здесь)")
    rows = run(site, "SELECT r.id, a.login, r.model, r.status, r.latency_ms, COALESCE(r.error_code, '-') "
                     "FROM llm_requests r JOIN accounts a ON a.id = r.account_id "
                     "WHERE (%s::text IS NULL OR a.login = %s) ORDER BY r.created_at DESC, r.id DESC LIMIT %s",
               (login, login, limit))
    table(["id", "login", "model", "status", "latency_ms", "error"], rows)


def request_try_rewrite(site, rid):
    say(site, "UPDATE завершённого запроса %d (должно быть отклонено)" % rid)
    run(site, "UPDATE llm_requests SET status = 'pending' WHERE id = %s", (rid,), fetch=False)


def request_try_delete_pending(site):
    rows = run(site, "SELECT id FROM llm_requests WHERE status = 'pending' ORDER BY id LIMIT 1")
    if not rows:
        print("  зависших запросов нет")
        return
    say(site, "DELETE pending-запроса %d (должно быть отклонено)" % rows[0][0])
    run(site, "DELETE FROM llm_requests WHERE id = %s", (rows[0][0],), fetch=False)


def close_stale(site, hours=1):
    """Сценарий 3: зависшие pending переводятся в failed с кодом abandoned."""
    say(site, "SELECT close_stale_pending('%d hour')" % hours)
    n = run(site, "SELECT close_stale_pending(make_interval(hours => %s))", (hours,))[0][0]
    print("  закрыто зависших запросов: %d" % n)


def build_profile(site, days=None):
    """Сценарий 2, шаг 1: площадка перестраивает витрину; через репликацию она попадает в центр."""
    d_to = date.today() + timedelta(days=1)
    d_from = date(2026, 11, 1) if days is None else date.today() - timedelta(days=days)
    say(site, "SELECT build_profile(%s, %s)" % (d_from, d_to))
    n = run(site, "SELECT build_profile(%s, %s)", (d_from, d_to))[0][0]
    print("  строк витрины на %s: %d" % (site, n))


def wait_center(site, expected, timeout=15):
    """Ждёт, пока центр получит от площадки столько же строк витрины."""
    end = time.time() + timeout
    while time.time() < end:
        got = run("center", "SELECT COUNT(*) FROM profile_daily WHERE site_id = %s", (site,),
                  user=ANALYST_USER, password=ANALYST_PASSWORD)[0][0]
        if got == expected:
            return got
        time.sleep(0.5)
    return got


def analyst_profile(limit=8):
    """Сценарий 2, шаг 2: аналитик читает профиль из центра; логинов здесь нет, только псевдонимы."""
    say("center", "SELECT profile_daily под ролью аналитика (реплицированные агрегаты)")
    rows = run("center",
               "SELECT site_id, LEFT(dev_ref, 10) AS dev, SUM(requests), SUM(completed), SUM(failed), SUM(pending), "
               "SUM(prompt_tokens + completion_tokens), ROUND(SUM(avg_latency_ms * requests) / SUM(requests), 1) "
               "FROM profile_daily GROUP BY site_id, dev_ref ORDER BY site_id, 3 DESC LIMIT %s", (limit,),
               user=ANALYST_USER, password=ANALYST_PASSWORD)
    table(["площадка", "псевдоним", "запросов", "успешно", "отказов", "pending", "токенов", "ср. задержка"], rows)
    fresh = run("center", "SELECT site_id, COALESCE(age::text, '-'), is_stale FROM profile_freshness ORDER BY 1",
                user=ANALYST_USER, password=ANALYST_PASSWORD)
    for site, age, stale in fresh:
        print("  данные %s: возраст %s%s" % (site, age, ", УСТАРЕЛИ" if stale else ""))


def center_has_no_requests():
    """Критерий контура: построчных запросов и учётных записей в центре нет, читать их оттуда нельзя."""
    say("center", "SELECT llm_requests (должно быть отклонено: таблицы нет в центре)")
    run("center", "SELECT COUNT(*) FROM llm_requests", user=ANALYST_USER, password=ANALYST_PASSWORD)


def analyst_write():
    say("center", "INSERT profile_daily под ролью аналитика (должно быть отклонено)")
    run("center", "DELETE FROM profile_daily", fetch=False, user=ANALYST_USER, password=ANALYST_PASSWORD)


def foreign_account(site):
    other = "site_b" if site == "site_a" else "site_a"
    say(site, "INSERT accounts с site_id=%s (чужая площадка, должно быть отклонено)" % other)
    account_create(site, "intruder", site_value=other)


# ------------------------------------------------------------ сквозной сценарий и меню

def demo():
    print("=== 1. Состояние узлов")
    nodes_state()
    print("\n=== 2. CRUD учётных записей (площадка A)")
    guarded(account_create, "site_a", "demo_dev", "developer")
    guarded(account_list, "site_a")
    guarded(account_update, "site_a", "demo_dev", False)
    guarded(account_update, "site_a", "demo_dev", True)
    print("\n=== 3. Сценарий: цепочка состояний запроса (площадка A)")
    first = guarded(proxy_request, "site_a", "demo_dev", "corp-llm-small", "ok")
    guarded(proxy_request, "site_a", "demo_dev", "corp-llm-medium", "timeout")
    guarded(proxy_request, "site_a", "demo_dev", "corp-llm-large", "5xx")
    guarded(requests_list, "site_a", "demo_dev")
    print("\n  Попытка вернуть завершённый запрос в pending:")
    if first:
        guarded(request_try_rewrite, "site_a", first[0])
    print("\n  Удаление учётной записи, у которой есть запросы:")
    guarded(account_delete, "site_a", "demo_dev")
    print("\n=== 4. Сценарий: закрытие зависших pending (площадка B)")
    guarded(request_try_delete_pending, "site_b")
    guarded(close_stale, "site_b", 1)
    print("\n=== 5. Сценарий: профиль разработчика (площадки -> центр)")
    for site in ("site_a", "site_b"):
        guarded(build_profile, site)
    for site in ("site_a", "site_b"):
        try:
            expected = run(site, "SELECT COUNT(*) FROM profile_daily")[0][0]
            print("  центр получил от %s строк: %d из %d" % (site, wait_center(site, expected), expected))
        except NodeDown as e:
            print("  ОТКАЗ УЗЛА: %s" % e)
    guarded(analyst_profile)
    print("\n=== 6. Отказы по критерию контура")
    guarded(foreign_account, "site_a")
    guarded(center_has_no_requests)
    guarded(analyst_write)
    print("\n=== 7. Отказ узла")
    print("  (остановите узел командой scripts/local_stand.sh stop site_b и повторите шаг 1)")


def menu():
    items = [
        ("1", "Состояние узлов", lambda: nodes_state()),
        ("2", "Список учётных записей площадки", lambda: guarded(account_list, ask_site())),
        ("3", "Создать учётную запись", lambda: guarded(account_create, ask_site(), input("  логин: ").strip(), "developer")),
        ("4", "Деактивировать/активировать запись", lambda: guarded(account_update, ask_site(), input("  логин: ").strip(),
                                                                    input("  активна? (y/n): ").strip() == "y")),
        ("5", "Удалить учётную запись", lambda: guarded(account_delete, ask_site(), input("  логин: ").strip())),
        ("6", "Список запросов площадки", lambda: guarded(requests_list, ask_site())),
        ("7", "Проксировать запрос (pending -> completed/failed)", lambda: guarded(
            proxy_request, ask_site(), input("  логин: ").strip(), "corp-llm-small",
            input("  исход upstream (ok/timeout/5xx): ").strip() or "ok")),
        ("8", "Закрыть зависшие pending", lambda: guarded(close_stale, ask_site(), 1)),
        ("9", "Перестроить витрину площадки", lambda: guarded(build_profile, ask_site())),
        ("10", "Профиль разработчиков в центре (аналитик)", lambda: guarded(analyst_profile)),
        ("11", "Проверки критерия (отказы)", lambda: [guarded(foreign_account, "site_a"), guarded(center_has_no_requests),
                                                        guarded(analyst_write)]),
        ("12", "Сквозной сценарий", demo),
    ]
    while True:
        print("\nМеню")
        for key, title, _ in items:
            print("  %-3s %s" % (key, title))
        print("  q   выход")
        choice = input("Пункт: ").strip().lower()
        if choice == "q":
            return
        action = next((a for k, _, a in items if k == choice), None)
        if action is None:
            print("Неизвестный пункт.")
            continue
        action()


def ask_site():
    value = input("  площадка (site_a/site_b) [site_a]: ").strip() or "site_a"
    if value not in ("site_a", "site_b"):
        raise NodeDown("неизвестная площадка %s" % value)
    return value


if __name__ == "__main__":
    try:
        demo() if "--demo" in sys.argv else menu()
    except (KeyboardInterrupt, EOFError):
        print()
