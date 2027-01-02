#!/bin/bash
# Updates the application without stopping it: ./deploy.sh <commit hash>
set -euo pipefail
cd "$(dirname "$0")"

export IMAGE_TAG="${1:?Usage: ./deploy.sh <commit hash>}"
SERVICES=(catalogo reservas notificaciones)

compose() {
    docker compose -f compose.yaml -f compose.prod.yaml "$@"
}

# Otherwise the data would end up in the system disk
if ! mountpoint -q /data; then
    echo "The data disk is not mounted in /data" >&2
    exit 1
fi
mkdir -p /data/postgres /data/rabbitmq

compose pull --quiet --policy missing "${SERVICES[@]}"
compose up --detach --wait postgres rabbitmq gateway

# Nginx only reads its configuration when it starts
if ! compose exec -T gateway cat /etc/nginx/conf.d/default.conf \
    | cmp -s - gateway/nginx.conf; then
    compose up --detach --wait --force-recreate gateway
fi

mapfile -t old < <(compose ps --all --quiet "${SERVICES[@]}")

# Start one new container of each service next to the old one
scale=()
for service in "${SERVICES[@]}"; do
    count=$(compose ps --all --quiet "$service" | wc -l)
    scale+=(--scale "$service=$((count + 1))")
done

if ! compose up --detach --no-deps --no-recreate --wait --wait-timeout 90 \
    "${scale[@]}" "${SERVICES[@]}"; then
    echo "The new version does not work, keeping the old one" >&2
    compose ps --all --quiet "${SERVICES[@]}" \
        | grep -vxF "$(printf '%s\n' "${old[@]:-none}")" \
        | xargs -r docker rm --force
    exit 1
fi

if [ "${#old[@]}" -gt 0 ]; then
    # The gateway looks up the services every 5 seconds
    sleep 6
    docker stop "${old[@]}"
    docker rm "${old[@]}"
fi

# Only one clock can run, so this one is replaced
compose up --detach --no-deps reservas-reloj
compose exec -T catalogo python -m app.seed

echo "Deployed $IMAGE_TAG"
