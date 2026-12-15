#!/usr/bin/env bash
set -e

RELEASE_NAME="webapp"
CHART_DIR="./helm/webapp"
NAMESPACE="h9jywa"

if ! command -v helm &> /dev/null; then
    echo "Error: helm is not installed."
    exit 1
fi

echo "Deploying/upgrading Helm release '${RELEASE_NAME}' in namespace '${NAMESPACE}'..."
helm upgrade --install "${RELEASE_NAME}" "${CHART_DIR}" \
    --namespace "${NAMESPACE}" \
    --create-namespace

echo ""
echo "Helm release status:"
helm status "${RELEASE_NAME}" -n "${NAMESPACE}"