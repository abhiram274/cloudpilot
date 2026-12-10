#!/usr/bin/env bash
set -euo pipefail

NEW_TAG="${1:-latest}"
CLOUDPILOT_DIR="${CLOUDPILOT_DIR:-/opt/cloudpilot}"
APP_IMAGE="${APP_IMAGE:-cloudpilot-api}"
HISTORY_FILE="${CLOUDPILOT_DIR}/.deploy_history"
CURRENT_TAG_FILE="${CLOUDPILOT_DIR}/.current_tag"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "${CLOUDPILOT_DIR}"

PREVIOUS_TAG=""
if [[ -f "${CURRENT_TAG_FILE}" ]]; then
  PREVIOUS_TAG="$(cat "${CURRENT_TAG_FILE}")"
fi

echo "[deploy] Deploying ${APP_IMAGE}:${NEW_TAG} (previous: ${PREVIOUS_TAG:-none})"

export APP_IMAGE="${APP_IMAGE}"
export APP_TAG="${NEW_TAG}"
export APP_VERSION="${NEW_TAG}"
export GIT_SHA="${NEW_TAG}"

# Pull target image when using a remote registry (e.g. ghcr.io/...)
if [[ "${APP_IMAGE}" == */* ]]; then
  docker compose pull cloudpilot-app
fi
docker compose up -d --no-deps --force-recreate cloudpilot-app

if "${SCRIPT_DIR}/healthcheck.sh"; then
  if [[ -n "${PREVIOUS_TAG}" && "${PREVIOUS_TAG}" != "${NEW_TAG}" ]]; then
    echo "${PREVIOUS_TAG}" >> "${HISTORY_FILE}"
  fi
  echo "${NEW_TAG}" > "${CURRENT_TAG_FILE}"
  echo "[deploy] Successfully deployed ${APP_IMAGE}:${NEW_TAG}."
  exit 0
fi

echo "[deploy] Health check failed for ${NEW_TAG}. Initiating automatic rollback..." >&2
if [[ -n "${PREVIOUS_TAG}" ]]; then
  "${SCRIPT_DIR}/rollback.sh" "${PREVIOUS_TAG}"
  exit 1
else
  echo "[deploy] ERROR: No previous healthy tag recorded; manual intervention required." >&2
  exit 1
fi
