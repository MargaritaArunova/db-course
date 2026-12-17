#!/bin/sh
# Инициализация узла-площадки при первом запуске контейнера: схема и синтетические данные.
set -e
psql -v ON_ERROR_STOP=1 -U postgres -d llmproxy -v site_id="$SITE_ID" -v salt="$SITE_SALT" -f /schema/site_schema.sql
psql -v ON_ERROR_STOP=1 -U postgres -d llmproxy -v site_id="$SITE_ID" -f /schema/seed_site.sql
