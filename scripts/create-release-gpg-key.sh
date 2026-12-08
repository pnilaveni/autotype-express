#!/usr/bin/env bash
# Create the project's release-signing GPG key and store it as GitHub Actions secrets.
#
# Run once, by the maintainer, from the repository root (Git Bash on Windows, or any shell on
# macOS/Linux), signed in to the GitHub CLI as pnilaveni:
#
#     bash scripts/create-release-gpg-key.sh "D:/safe-place/autotype-express-gpg-backup"
#
# What it does:
#   1. creates an Ed25519 signing key (valid 3 years) with a random passphrase, in a temporary
#      keyring that is deleted at the end
#   2. writes the public key to packaging/release-key.asc (commit this file)
#   3. stores the private key and passphrase as secrets of the "release" environment and the
#      fingerprint as the GPG_RELEASE_FINGERPRINT variable, without printing them
#   4. writes a backup (private key, passphrase, revocation certificate) to the folder you give;
#      move that folder to offline storage or a password manager and keep it private
set -euo pipefail

REPO="pnilaveni/autotype-express"
UID_STRING="AutoType Express releases <38710091+pnilaveni@users.noreply.github.com>"
backup="${1:?usage: $0 BACKUP_FOLDER (outside the repository)}"

case "$(cd "$(dirname "$backup")" 2>/dev/null && pwd)/" in
  "$(pwd)"/*) echo "The backup folder must be outside the repository." >&2; exit 1 ;;
esac
[ "$(gh api user -q .login)" = pnilaveni ] || { echo "Sign in to gh as pnilaveni first." >&2; exit 1; }
gh api "repos/$REPO/environments/release" >/dev/null || { echo "The release environment is missing." >&2; exit 1; }

mkdir -p "$backup"
GNUPGHOME="$(mktemp -d)"; export GNUPGHOME
trap 'gpgconf --kill gpg-agent >/dev/null 2>&1 || true; rm -rf "$GNUPGHOME"' EXIT
chmod 700 "$GNUPGHOME"

passphrase="$(head -c 32 /dev/urandom | base64 | tr -d '/+=\n' | head -c 40)"
gpg --batch --pinentry-mode loopback --passphrase "$passphrase" \
  --quick-gen-key "$UID_STRING" ed25519 sign 3y
fpr="$(gpg --batch --with-colons --list-secret-keys | awk -F: '/^fpr:/ {print $10; exit}')"

gpg --batch --armor --export "$fpr" > packaging/release-key.asc
gpg --batch --pinentry-mode loopback --passphrase "$passphrase" --armor \
  --export-secret-keys "$fpr" > "$backup/release-key-PRIVATE.asc"
printf '%s\n' "$passphrase" > "$backup/release-key-PASSPHRASE.txt"
cp "$GNUPGHOME/openpgp-revocs.d/$fpr.rev" "$backup/release-key-REVOCATION.rev"
cp packaging/release-key.asc "$backup/release-key-public.asc"
printf 'Fingerprint: %s\nCreated: %s\nRepository: %s\n' "$fpr" "$(date -u +%F)" "$REPO" \
  > "$backup/README.txt"

gh secret set GPG_RELEASE_KEY --env release -R "$REPO" < "$backup/release-key-PRIVATE.asc"
printf '%s' "$passphrase" | gh secret set GPG_RELEASE_KEY_PASSPHRASE --env release -R "$REPO"
gh variable set GPG_RELEASE_FINGERPRINT -R "$REPO" --body "$fpr"
unset passphrase

echo
echo "Release key created. Fingerprint: $fpr"
echo "Public key: packaging/release-key.asc (commit it)."
echo "Backup written to: $backup  <- move it to offline storage; never commit or share it."
