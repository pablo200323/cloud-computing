#!/bin/bash
set -e

create_database() {
    psql -v ON_ERROR_STOP=1 -v name="$1" -v password="$2" \
        --username "$POSTGRES_USER" <<'SQL'
CREATE USER :"name" PASSWORD :'password';
CREATE DATABASE :"name" OWNER :"name";
-- By default any user can connect to any database
REVOKE CONNECT ON DATABASE :"name" FROM PUBLIC;
SQL
}

create_database catalogo "$CATALOGO_DB_PASSWORD"
create_database reservas "$RESERVAS_DB_PASSWORD"
create_database notificaciones "$NOTIFICACIONES_DB_PASSWORD"
