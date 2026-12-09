#!/usr/bin/env bash
# Submit one file to Apple's notary service, wait for the result, and fail unless Apple accepted
# it. On rejection, print Apple's log so the release run shows why.
#
#     bash scripts/notarize.sh "path/to/file.zip|.dmg"
#
# Credentials come from the environment, as set by the release workflow:
#   NOTARY_MODE=api-key   RUNNER_TEMP/notary-key.p8, APPLE_API_KEY_ID, APPLE_API_ISSUER_ID
#   NOTARY_MODE=apple-id  APPLE_ID, APPLE_TEAM_ID, APPLE_APP_PASSWORD
# NOTARYTOOL can point to a stand-in for tests (default: "xcrun notarytool").
set -euo pipefail

file="${1:?usage: $0 FILE}"
[ -f "$file" ] || { echo "::error::$file does not exist."; exit 1; }
read -r -a tool <<< "${NOTARYTOOL:-xcrun notarytool}"

case "${NOTARY_MODE:-}" in
  api-key) auth=(--key "$RUNNER_TEMP/notary-key.p8" --key-id "$APPLE_API_KEY_ID" --issuer "$APPLE_API_ISSUER_ID") ;;
  apple-id) auth=(--apple-id "$APPLE_ID" --team-id "$APPLE_TEAM_ID" --password "$APPLE_APP_PASSWORD") ;;
  *) echo "::error::NOTARY_MODE must be api-key or apple-id."; exit 1 ;;
esac

field() { python3 -c 'import json, sys; print(json.loads(sys.stdin.read() or "{}").get(sys.argv[1], ""))' "$1"; }

result=$("${tool[@]}" submit "$file" "${auth[@]}" --wait --timeout 30m --output-format json) || true
status=$(printf '%s' "$result" | field status)
id=$(printf '%s' "$result" | field id)
echo "Notarization of $(basename "$file"): ${status:-no result} ${id:+(submission $id)}"

if [ "$status" != Accepted ]; then
  if [ -n "$id" ]; then "${tool[@]}" log "$id" "${auth[@]}" || true; fi
  echo "::error::Apple did not accept $(basename "$file") for notarization (${status:-no result})."
  exit 1
fi
