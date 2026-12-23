#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 -v password="$CATALOGO_DB_PASSWORD" \
    --username "$POSTGRES_USER" <<'SQL'
CREATE USER catalogo PASSWORD :'password';
CREATE DATABASE catalogo OWNER catalogo;
-- By default any user can connect to any database
REVOKE CONNECT ON DATABASE catalogo FROM PUBLIC;
SQL
