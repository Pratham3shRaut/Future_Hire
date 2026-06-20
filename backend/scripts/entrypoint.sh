#!/usr/bin/env bash
# Container entrypoint. First arg selects the process role.
set -euo pipefail

role="${1:-api}"

case "$role" in
  api)
    echo "[entrypoint] running migrations..."
    alembic upgrade head || echo "[entrypoint] migrations skipped/failed (continuing)"
    echo "[entrypoint] starting API..."
    exec gunicorn app.main:app \
      --worker-class uvicorn.workers.UvicornWorker \
      --workers "${WEB_CONCURRENCY:-4}" \
      --bind 0.0.0.0:8000 \
      --timeout 120 \
      --access-logfile - \
      --error-logfile -
    ;;
  worker)
    exec celery -A app.workers.celery_app worker --loglevel="${LOG_LEVEL:-INFO}" -Q default,ai,notifications
    ;;
  beat)
    exec celery -A app.workers.celery_app beat --loglevel="${LOG_LEVEL:-INFO}"
    ;;
  flower)
    exec celery -A app.workers.celery_app flower --port=5555
    ;;
  *)
    exec "$@"
    ;;
esac
