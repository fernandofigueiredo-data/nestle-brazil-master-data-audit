#!/usr/bin/env bash
# Cluster Postgres local do projeto (porta 5433, autenticação trust só em localhost).
# Uso: scripts/db.sh init | start | stop | status | psql
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
PGBIN="${PGBIN:-/Library/PostgreSQL/18/bin}"
PGDATA="$RAIZ/.pgdata"
PORTA="${PGPORT:-5433}"
BANCO="off_nestle"

case "${1:-status}" in
  init)
    "$PGBIN/initdb" -D "$PGDATA" -U "$USER" --auth=trust --encoding=UTF8 --locale=C
    echo "listen_addresses = 'localhost'" >> "$PGDATA/postgresql.conf"
    echo "port = $PORTA" >> "$PGDATA/postgresql.conf"
    "$PGBIN/pg_ctl" -D "$PGDATA" -l "$RAIZ/.pglog" -w start
    "$PGBIN/createdb" -h localhost -p "$PORTA" "$BANCO"
    ;;
  start)  "$PGBIN/pg_ctl" -D "$PGDATA" -l "$RAIZ/.pglog" -w start ;;
  stop)   "$PGBIN/pg_ctl" -D "$PGDATA" -w stop ;;
  status) "$PGBIN/pg_ctl" -D "$PGDATA" status ;;
  psql)   shift; "$PGBIN/psql" -h localhost -p "$PORTA" -d "$BANCO" "$@" ;;
  *) echo "uso: $0 init|start|stop|status|psql" >&2; exit 1 ;;
esac
