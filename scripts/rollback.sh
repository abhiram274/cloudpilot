#!/usr/bin/env bash
set -euo pipefail

TARGET_TAG="${1:-}"
CLOUDPILOT_DIR="${CLOUDPILOT_DIR:-/opt/cloudpilot}"
APP_IMAGE="${APP_IMAGE:-cloudpilot-api}"
HISTORY_FILE="${CLOUDPILOT_DIR}/.deploy_history"
CURRENT_TAG_FILE="${CLOUDPILOT_DIR}/.current_tag"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "${CLOUDPILOT_DIR}"

if [[ -z "${TARGET_TAG}" ]]; then
  if [[ ! -s "${HISTORY_FILE}" ]]; then
    echo "[rollback] ERROR: No deployment history found at ${HISTORY_FILE}." >&2
    exit 1
  fi
  TARGET_TAG="$(tail -n 1 "${HISTORY_FILE}")"
fi

echo "[rollback] Rolling back to ${APP_IMAGE}:${TARGET_TAG}..."

export APP_IMAGE="${APP_IMAGE}"
export APP_TAG="${TARGET_TAG}"
export APP_VERSION="${TARGET_TAG}"
export GIT_SHA="${TARGET_TAG}"

if [[ "${APP_IMAGE}" == */* ]]; then
  docker compose pull cloudpilot-app
fi
docker compose up -d --no-deps --force-recreate cloudpilot-app

if "${SCRIPT_DIR}/healthcheck.sh"; then
  echo "${TARGET_TAG}" > "${CURRENT_TAG_FILE}"
  echo "[rollback] Rollback to ${APP_IMAGE}:${TARGET_TAG} succeeded and passed health checks."
  exit 0
fi

echo "[rollback] CRITICAL: Rollback to ${TARGET_TAG} failed health checks!" >&2
exit 1
