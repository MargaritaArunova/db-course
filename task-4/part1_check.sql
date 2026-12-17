-- Проверка streaming replication. Запросы 1-3, 8 и 9 выполняются на мастере (ВМ1), 4-7 и 10 на реплике (ВМ2).

-- 1. Активные WAL-отправители и состояние репликации (на мастере).
SELECT pid, application_name, client_addr, state, sent_lsn, write_lsn, flush_lsn, replay_lsn,
       write_lag, flush_lag, replay_lag, sync_state
FROM pg_stat_replication
ORDER BY application_name;

-- 2. Текущая позиция WAL мастера.
SELECT pg_current_wal_lsn() AS master_lsn;

-- 3. Отставание реплики в байтах по каждому отправителю.
SELECT application_name, state,
       pg_wal_lsn_diff(pg_current_wal_lsn(), sent_lsn)   AS not_sent_bytes,
       pg_wal_lsn_diff(pg_current_wal_lsn(), flush_lsn)  AS not_flushed_bytes,
       pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS not_replayed_bytes
FROM pg_stat_replication;

-- 4. Является ли сервер репликой: true на реплике, false на мастере.
SELECT pg_is_in_recovery() AS is_standby;

-- 5. Состояние приёмника WAL на реплике.
SELECT status, receive_start_lsn, flushed_lsn, last_msg_receipt_time, sender_host, sender_port
FROM pg_stat_wal_receiver;

-- 6. Время последнего применённого на реплике изменения.
SELECT pg_last_xact_replay_timestamp() AS last_replayed_at;

-- 7. Сверка данных: на мастере и на реплике числа должны совпасть.
SELECT (SELECT COUNT(*) FROM students)                          AS students,
       (SELECT COUNT(*) FILTER (WHERE is_budget) FROM students) AS budget,
       (SELECT COUNT(*) FROM grades)                            AS grades,
       (SELECT COUNT(*) FROM attendance)                        AS attendance;

-- 8. Слоты репликации, если они используются (на мастере).
SELECT slot_name, slot_type, active, restart_lsn FROM pg_replication_slots;

-- 9. Число накопленных сегментов WAL на мастере.
SELECT COUNT(*) AS wal_files FROM pg_ls_dir('pg_wal') AS f WHERE f ~ '^[0-9A-F]{24}$';

-- 10. Попытка записи на реплике должна завершиться ошибкой read-only transaction.
UPDATE students SET email = email WHERE id = 1;
