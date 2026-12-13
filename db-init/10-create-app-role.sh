#!/bin/sh
set -eu

psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set=ON_ERROR_STOP=1 \
  --set=app_password="$APP_DB_PASSWORD" <<'SQL'
CREATE ROLE pulih_app LOGIN PASSWORD :'app_password';
ALTER DATABASE sigap OWNER TO pulih_app;
SQL
