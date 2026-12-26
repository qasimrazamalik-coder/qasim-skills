#!/usr/bin/env bash
# Package the Claude Code skill for distribution.
#
# Produces dist/<skill-name>[-<version>].zip with this layout so that
# extracting into ~/.claude/skills/ (or .claude/skills/ in a project)
# drops the skill straight into place:
#
#   <skill-name>/
#     SKILL.md
#     LICENSE
#     references/...
#
# Usage: scripts/package-skill.sh [version]
#   version — optional, appended to the zip filename (e.g. "v1.0.0").
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL_MD="${REPO_ROOT}/SKILL.md"

if [[ ! -f "${SKILL_MD}" ]]; then
  echo "error: ${SKILL_MD} not found" >&2
  exit 1
fi

SKILL_NAME="$(awk '/^name:[[:space:]]*/ {sub(/^name:[[:space:]]*/, ""); print; exit}' "${SKILL_MD}")"
if [[ -z "${SKILL_NAME}" ]]; then
  echo "error: could not read 'name:' from SKILL.md frontmatter" >&2
  exit 1
fi

VERSION="${1:-}"
DIST_DIR="${REPO_ROOT}/dist"
STAGE_DIR="${DIST_DIR}/${SKILL_NAME}"

if [[ -n "${VERSION}" ]]; then
  ZIP_PATH="${DIST_DIR}/${SKILL_NAME}-${VERSION}.zip"
else
  ZIP_PATH="${DIST_DIR}/${SKILL_NAME}.zip"
fi

rm -rf "${DIST_DIR}"
mkdir -p "${STAGE_DIR}"

cp "${SKILL_MD}" "${STAGE_DIR}/SKILL.md"
[[ -f "${REPO_ROOT}/LICENSE" ]] && cp "${REPO_ROOT}/LICENSE" "${STAGE_DIR}/LICENSE"
[[ -d "${REPO_ROOT}/references" ]] && cp -R "${REPO_ROOT}/references" "${STAGE_DIR}/references"

(cd "${DIST_DIR}" && zip -rq "${ZIP_PATH}" "${SKILL_NAME}")

echo "Built ${ZIP_PATH}"
