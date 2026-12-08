# SurchargeSnap API. Build from the REPO ROOT, so the context includes data/samples:
#   fly deploy --config apps/api/fly.toml --dockerfile apps/api/Dockerfile
FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# WeasyPrint (audit-pack and contract PDFs) needs Pango and HarfBuzz at runtime.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libharfbuzz-subset0 \
        libfontconfig1 fonts-dejavu-core shared-mime-info \
    && rm -rf /var/lib/apt/lists/*

# The app resolves its data root as <repo>/data (parents[4] of app/core/tenancy.py).
# With the code at /app/apps/api, that root is /app/data.
WORKDIR /app/apps/api

COPY apps/api/requirements.txt ./
RUN pip install -r requirements.txt

COPY apps/api/app ./app
COPY data/samples /app/data/samples
RUN useradd --system --uid 10001 --home /app app \
    && mkdir -p /app/data/warehouse \
    && chown -R app:app /app/data

USER app
EXPOSE 8080

# One worker only. Tenant files are JSON and Parquet on a single volume, with no cross-process locking.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--proxy-headers"]
