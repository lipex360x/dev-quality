#!/usr/bin/env bash
set -euo pipefail

readonly BINARY_FOLDER="node_modules/.bin"

tool="$1"
vite_plus_subcommand="$2"
shift 2

if [[ -e "${BINARY_FOLDER}/${tool}" ]]; then
  exec "${BINARY_FOLDER}/${tool}" "$@"
fi
if [[ -e "${BINARY_FOLDER}/vp" ]]; then
  exec "${BINARY_FOLDER}/vp" "${vite_plus_subcommand}" "$@"
fi
echo "${tool}: neither ${BINARY_FOLDER}/${tool} nor ${BINARY_FOLDER}/vp exists. Install ${tool} or vite-plus." >&2
exit 1
