#!/usr/bin/env sh
# Cadangan harian database PULIH production (Docker atau Podman Compose).
# Cron: 0 2 * * * cd /home/admin/apps/pulih && sh scripts/backup_db.sh
set -eu
umask 077

project="${COMPOSE_PROJECT_NAME:-pulih-prod}"
db_user="${PULIH_DB_USER:-pulih_app}"
runtime="${CONTAINER_RUNTIME:-podman}"

if [ "$runtime" = "podman" ]; then
    compose() {
        podman compose -p "$project" -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.tunnel.yml "$@"
    }
elif [ "$runtime" = "docker" ]; then
    compose() {
        docker compose -p "$project" -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.tunnel.yml "$@"
    }
else
    echo "CONTAINER_RUNTIME harus podman atau docker" >&2
    exit 2
fi

mkdir -p backups
nama="backups/pulih-$(date +%Y%m%d-%H%M).sql.gz"
dump="backups/.pulih-$(date +%Y%m%d-%H%M).sql"
terkompresi="${nama}.tmp"
trap 'rm -f "$dump" "$terkompresi"' EXIT HUP INT TERM

compose exec -T db pg_dump -U "$db_user" sigap > "$dump"
gzip -c "$dump" > "$terkompresi"
mv -- "$terkompresi" "$nama"
chmod 600 "$nama"
rm -f "$dump"
ls -1t backups/pulih-*.sql.gz | tail -n +15 | xargs -r rm --
echo "cadangan: $nama"
