# Часть 1 — Настройка Streaming Replication PostgreSQL

## Архитектура

- ВМ1 (мастер): IP 192.168.1.10, PostgreSQL 16, полная база данных университета
- ВМ2 (реплика): IP 192.168.1.20, PostgreSQL 16, физическая реплика ВМ1 в режиме hot standby

## Шаг 1 — Подготовка ВМ1 (мастер)

### 1.1 Создать пользователя для репликации

```sql
-- Выполнить на ВМ1 под пользователем postgres
CREATE ROLE replicator WITH REPLICATION LOGIN PASSWORD 'replicator_pass';
```

### 1.2 Настроить postgresql.conf на ВМ1

Файл обычно находится по пути `/etc/postgresql/16/main/postgresql.conf`.

```ini
# Включить WAL-архивирование и режим репликации
wal_level = replica
max_wal_senders = 5
wal_keep_size = 256
listen_addresses = '*'
hot_standby = on
```

Применить изменения:

```bash
sudo systemctl restart postgresql
```

### 1.3 Настроить pg_hba.conf на ВМ1

Файл `/etc/postgresql/16/main/pg_hba.conf`. Добавить строку, разрешающую подключение реплики:

```
# Разрешить репликацию с ВМ2
host    replication     replicator      192.168.1.20/32         scram-sha-256
```

Перезагрузить конфигурацию (без перезапуска сервиса):

```bash
sudo -u postgres psql -c "SELECT pg_reload_conf();"
```

## Шаг 2 — Подготовка ВМ2 (реплика)

### 2.1 Остановить PostgreSQL и очистить каталог данных

```bash
sudo systemctl stop postgresql
sudo rm -rf /var/lib/postgresql/16/main/*
```

### 2.2 Снять базовую резервную копию с ВМ1

Выполнить на ВМ2 от имени пользователя postgres:

```bash
sudo -u postgres pg_basebackup \
    --host=192.168.1.10 \
    --username=replicator \
    --pgdata=/var/lib/postgresql/16/main \
    --wal-method=stream \
    --progress \
    --verbose
```

Команда запросит пароль пользователя replicator.

### 2.3 Создать файл standby.signal

```bash
sudo -u postgres touch /var/lib/postgresql/16/main/standby.signal
```

Наличие этого файла переводит PostgreSQL в режим реплики (standby).

### 2.4 Настроить postgresql.conf на ВМ2

Файл `/etc/postgresql/16/main/postgresql.conf` на ВМ2:

```ini
# Параметры подключения к мастеру
primary_conninfo = 'host=192.168.1.10 port=5432 user=replicator password=replicator_pass application_name=vm2_replica'
hot_standby = on
```

### 2.5 Запустить PostgreSQL на ВМ2

```bash
sudo systemctl start postgresql
```

## Шаг 3 — Проверка репликации

### 3.1 Проверить статус WAL-отправителей на ВМ1

```bash
sudo -u postgres psql -c "SELECT * FROM pg_stat_replication;"
```

В выводе должна быть строка с `application_name = 'vm2_replica'` и `state = 'streaming'`.

### 3.2 Проверить, что ВМ2 является репликой

```bash
sudo -u postgres psql -c "SELECT pg_is_in_recovery();"
```

Результат должен быть `t` (true).

### 3.3 Проверить задержку репликации

```bash
# На ВМ1
sudo -u postgres psql -c "SELECT write_lag, flush_lag, replay_lag FROM pg_stat_replication;"
```

### 3.4 Проверить работу скриптов задания 1 на реплике

```bash
# Подключиться к ВМ2 и выполнить тестовый запрос (только SELECT, реплика read-only)
psql -h 192.168.1.20 -U student_user -d university -c "
  SELECT s.last_name, s.first_name, g.name
  FROM students s
  JOIN groups g ON s.group_id = g.id
  LIMIT 10;
"
```

## Шаг 4 — Мониторинг репликации

### 4.1 Проверить LSN-разрыв между мастером и репликой

```bash
# На ВМ1
sudo -u postgres psql -c "
  SELECT
      application_name,
      pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS replication_lag_bytes
  FROM pg_stat_replication;
"
```

### 4.2 Проверить состояние WAL-приёмника на ВМ2

```bash
sudo -u postgres psql -c "SELECT * FROM pg_stat_wal_receiver;"
```

## Схема репликации

```
ВМ1 (мастер)                     ВМ2 (реплика / hot standby)
+------------------+              +------------------+
|  PostgreSQL 16   |  streaming   |  PostgreSQL 16   |
|  university DB   | -----------> |  university DB   |
|  (read/write)    |   WAL stream |  (read-only)     |
+------------------+              +------------------+
     192.168.1.10                      192.168.1.20
```

## Возможные проблемы

| Проблема | Решение |
|---|---|
| `pg_basebackup` не подключается | Проверить pg_hba.conf на мастере и firewall |
| Реплика не стартует | Проверить права на каталог данных: `chown -R postgres:postgres /var/lib/postgresql/16/main` |
| `state = 'startup'` вместо `'streaming'` | Дать реплике время догнать мастера по WAL |
| Ошибка аутентификации | Убедиться, что пароль в `primary_conninfo` совпадает с паролем роли replicator |
