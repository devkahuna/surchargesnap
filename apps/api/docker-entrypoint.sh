#!/bin/sh
# Container entrypoint for the API image.
#
# Fly mounts the data volume at /app/data/warehouse owned by root. The API runs as `app`
# (uid 10001) and writes Parquet, tenant JSON, and the encrypted vault there, so the mount
# has to be handed over before privileges are dropped. Without this the first write after a
# deploy fails with PermissionError.
#
# If the container is started with an explicit --user, the chown is skipped and the command
# runs as that user, exactly as before.
set -eu

if [ "$(id -u)" = "0" ]; then
    mkdir -p /app/data/warehouse
    # Recursive: a volume prepared by an earlier root-owned start may still have root-owned
    # children. The volume is small (single-digit GB), so this costs milliseconds.
    chown -R app:app /app/data/warehouse
    exec gosu app "$@"
fi

exec "$@"
