#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${HEALTHCHECK_URL:-http://127.0.0.1:8000}"
MAX_RETRIES="${HEALTHCHECK_RETRIES:-12}"
RETRY_INTERVAL="${HEALTHCHECK_INTERVAL:-5}"

echo "[healthcheck] Verifying service at ${BASE_URL} (max ${MAX_RETRIES} attempts)..."

for attempt in $(seq 1 "${MAX_RETRIES}"); do
  if curl -fsS --max-time 5 "${BASE_URL}/health" >/dev/null 2>&1 && \
     curl -fsS --max-time 5 "${BASE_URL}/ready" >/dev/null 2>&1; then
    echo "[healthcheck] Service is healthy and ready (attempt ${attempt}/${MAX_RETRIES})."
    exit 0
  fi

  echo "[healthcheck] Attempt ${attempt}/${MAX_RETRIES} failed; retrying in ${RETRY_INTERVAL}s..."
  sleep "${RETRY_INTERVAL}"
done

echo "[healthcheck] ERROR: Service failed health/readiness checks after ${MAX_RETRIES} attempts." >&2
exit 1
