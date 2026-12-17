#!/usr/bin/env bash
# Локальный стенд без Docker: три экземпляра PostgreSQL (site_a, site_b, center) на разных портах.
# Команды: up | down | start <узел> | stop <узел> | status. PG_BIN и LD_LIBRARY_PATH задаются окружением.
set -euo pipefail

PG_BIN="${PG_BIN:?Укажите каталог с initdb, pg_ctl и psql в PG_BIN}"
BASE="${STAND_DIR:-/tmp/cw_stand}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SALT_A="${SALT_A:-stand-salt-a}"
SALT_B="${SALT_B:-stand-salt-b}"

declare -A PORT=( [site_a]=5451 [site_b]=5452 [center]=5453 )
PSQL="$PG_BIN/psql -h 127.0.0.1 -U postgres -v ON_ERROR_STOP=1 -q"

init_node() {
    local node="$1"
    rm -rf "$BASE/$node"
    "$PG_BIN/initdb" -D "$BASE/$node" -U postgres --auth=trust -E UTF8 --locale=C.UTF-8 >/dev/null
    cat >> "$BASE/$node/postgresql.conf" <<EOF
port = ${PORT[$node]}
listen_addresses = '127.0.0.1'
unix_socket_directories = '$BASE'
wal_level = logical
max_wal_senders = 10
max_replication_slots = 10
max_slot_wal_keep_size = 512MB
EOF
}

start_node() {
    "$PG_BIN/pg_ctl" -D "$BASE/$1" -l "$BASE/$1.log" -o "-p ${PORT[$1]}" start -w >/dev/null
    echo "$1 запущен на порту ${PORT[$1]}"
}

stop_node() {
    "$PG_BIN/pg_ctl" -D "$BASE/$1" stop -m fast >/dev/null 2>&1 && echo "$1 остановлен" || echo "$1 уже остановлен"
}

case "${1:-}" in
    up)
        mkdir -p "$BASE"
        for n in site_a site_b center; do init_node "$n"; start_node "$n"; done
        for n in site_a site_b; do $PSQL -p "${PORT[$n]}" -c "CREATE DATABASE llmproxy"; done
        $PSQL -p "${PORT[center]}" -c "CREATE DATABASE llmproxy"
        $PSQL -p 5451 -d llmproxy -v site_id=site_a -v salt="$SALT_A" -f "$HERE/sql/site_schema.sql"
        $PSQL -p 5452 -d llmproxy -v site_id=site_b -v salt="$SALT_B" -f "$HERE/sql/site_schema.sql"
        $PSQL -p 5451 -d llmproxy -v site_id=site_a -f "$HERE/sql/seed_site.sql" >/dev/null
        $PSQL -p 5452 -d llmproxy -v site_id=site_b -f "$HERE/sql/seed_site.sql" >/dev/null
        $PSQL -p 5453 -d llmproxy \
            -v a_conn="host=127.0.0.1 port=5451 dbname=llmproxy user=postgres" \
            -v b_conn="host=127.0.0.1 port=5452 dbname=llmproxy user=postgres" \
            -f "$HERE/sql/center_schema.sql"
        echo "Стенд развёрнут"
        ;;
    down)
        for n in center site_b site_a; do stop_node "$n"; done
        ;;
    start) start_node "${2:?узел}" ;;
    stop)  stop_node "${2:?узел}" ;;
    status)
        for n in site_a site_b center; do
            "$PG_BIN/pg_ctl" -D "$BASE/$n" status >/dev/null 2>&1 && echo "$n: работает (порт ${PORT[$n]})" || echo "$n: остановлен"
        done
        ;;
    *) echo "Использование: $0 up|down|start <узел>|stop <узел>|status"; exit 2 ;;
esac
