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

# Record each file like app.migrate does, so it only applies the new ones later
create_tables() {
    local run=(psql -v ON_ERROR_STOP=1 --username "$1" --dbname "$1")

    "${run[@]}" -c "CREATE TABLE migraciones (
        nombre text PRIMARY KEY,
        aplicada_en timestamptz NOT NULL DEFAULT now()
    )"
    for file in "/sql/$1"/*.sql; do
        "${run[@]}" --single-transaction -f "$file" \
            -c "INSERT INTO migraciones (nombre) VALUES ('$(basename "$file")')"
    done
}

create_database catalogo "$CATALOGO_DB_PASSWORD"
create_database reservas "$RESERVAS_DB_PASSWORD"
create_database notificaciones "$NOTIFICACIONES_DB_PASSWORD"

create_tables catalogo
create_tables reservas
create_tables notificaciones
