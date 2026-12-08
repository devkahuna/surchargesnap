# SurchargeSnap API. Build from the REPO ROOT, so the context includes data/samples:
#   from the repo root:  fly deploy
# (fly.toml at the repo root points [build].dockerfile at this file.)
FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# WeasyPrint (audit-pack and contract PDFs) needs Pango and HarfBuzz at runtime.
# gosu lets the entrypoint hand the mounted volume to `app`, then drop root.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libharfbuzz-subset0 \
        libfontconfig1 fonts-dejavu-core shared-mime-info gosu \
    && rm -rf /var/lib/apt/lists/*

# The app resolves its data root as <repo>/data (parents[4] of app/core/tenancy.py).
# With the code at /app/apps/api, that root is /app/data.
WORKDIR /app/apps/api

COPY apps/api/requirements.txt ./
RUN pip install -r requirements.txt

COPY apps/api/app ./app
COPY data/samples /app/data/samples
COPY apps/api/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod 0755 /usr/local/bin/docker-entrypoint.sh \
    && useradd -M -u 10001 -d /app -s /usr/sbin/nologin app \
    && mkdir -p /app/data/warehouse /app/.cache \
    && chown -R app:app /app/data /app/.cache

# WeasyPrint's fontconfig writes a font cache under XDG_CACHE_HOME. Without a writable
# directory it logs "No writable cache directories" on every render.
ENV XDG_CACHE_HOME=/app/.cache

# No USER line: the entrypoint starts as root only to chown the Fly volume, then execs
# the server as `app` (uid 10001) through gosu.
EXPOSE 8080

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
# One worker only. Tenant files are JSON and Parquet on a single volume, with no cross-process locking.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--proxy-headers"]
