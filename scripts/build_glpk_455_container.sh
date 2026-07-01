#!/usr/bin/env bash
set -euo pipefail

IMAGE_TAG="cars-glpk:4.55"
GLPK_SHA256="UNVERIFIED"
DOCKERFILE_DIR="containers/glpk-4.55"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --tag)
      IMAGE_TAG="$2"
      shift 2
      ;;
    --sha256)
      GLPK_SHA256="$2"
      shift 2
      ;;
    --dockerfile-dir)
      DOCKERFILE_DIR="$2"
      shift 2
      ;;
    -h|--help)
      cat <<'USAGE'
Build the legacy GLPK 4.55 Docker image.

Usage:
  scripts/build_glpk_455_container.sh [--tag cars-glpk:4.55] [--sha256 SHA256]

Options:
  --tag TAG             Docker image tag to build.
  --sha256 SHA256      Expected SHA-256 of the GLPK 4.55 tarball.
  --dockerfile-dir DIR Directory containing the GLPK 4.55 Dockerfile.
USAGE
      exit 0
      ;;
    *)
      echo "unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

docker build \
  --build-arg GLPK_VERSION=4.55 \
  --build-arg GLPK_SHA256="${GLPK_SHA256}" \
  -t "${IMAGE_TAG}" \
  "${DOCKERFILE_DIR}"
