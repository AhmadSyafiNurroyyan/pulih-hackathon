#!/usr/bin/env sh
# Cadangan harian database PULIH (Docker Compose). Simpan 14 cadangan terakhir.
# Cron: 0 2 * * * cd /opt/pulih && sh scripts/backup_db.sh
set -eu
mkdir -p backups
nama="backups/pulih-$(date +%Y%m%d-%H%M).sql.gz"
docker compose exec -T db pg_dump -U sigap sigap | gzip > "$nama"
ls -1t backups/pulih-*.sql.gz | tail -n +15 | xargs -r rm --
echo "cadangan: $nama"
