#!/usr/bin/env bash
# Create the project's release-signing GPG key and store it as GitHub Actions secrets.
#
# Run once, by the maintainer, from the repository root (Git Bash on Windows, or any shell on
# macOS/Linux), signed in to the GitHub CLI as pnilaveni:
#
#     bash scripts/create-release-gpg-key.sh "D:/AutoTypeExpress-GPG-backup"
#
# What it does:
#   1. refuses to run if a release key already exists (packaging/release-key.asc, the
#      GPG_RELEASE_FINGERPRINT variable or the release-environment GPG secrets), so an existing
#      key is never replaced by accident
#   2. creates an Ed25519 signing key (valid 3 years) for the maintainer's GitHub noreply
#      address with a random passphrase, in a temporary keyring that is deleted at the end
#   3. checks the key before storing anything: signs a test message and verifies it with only
#      the public key, and re-imports the backup to confirm it holds the same key
#   4. writes the public key to packaging/release-key.asc (commit this file)
#   5. stores the private key and passphrase as secrets of the "release" environment and the
#      fingerprint as the GPG_RELEASE_FINGERPRINT variable. The passphrase never appears on a
#      command line or in the output
#   6. writes a backup (private key, passphrase, revocation certificate) to the folder you give;
#      move that folder to offline storage or a password manager and keep it private
set -euo pipefail

REPO="pnilaveni/autotype-express"
UID_STRING="Poosa Nilaveni (AutoType Express release signing) <38710091+pnilaveni@users.noreply.github.com>"
PUBLIC_KEY="packaging/release-key.asc"
backup="${1:?usage: $0 BACKUP_FOLDER (outside the repository)}"

fail() { echo "Stopped: $*" >&2; exit 1; }

# ------------------------------------------------------------------ checks before anything
[ -f scripts/create-release-gpg-key.sh ] && [ -d packaging ] ||
  fail "run this from the repository root."
command -v gpg >/dev/null || fail "gpg is not installed (Git for Windows includes it)."
command -v gh >/dev/null || fail "the GitHub CLI (gh) is not installed."

backup_parent="$(cd "$(dirname "$backup")" 2>/dev/null && pwd)" ||
  fail "the parent folder of $backup does not exist."
case "$backup_parent/" in
  "$(pwd)"/*) fail "the backup folder must be outside the repository." ;;
esac
case "$backup_parent" in
  *OneDrive*|*Dropbox*|*"Google Drive"*|*iCloud*)
    fail "the backup folder is inside a cloud-synced folder; choose a local or external drive." ;;
esac
if [ -d "$backup" ] && [ -n "$(ls -A "$backup" 2>/dev/null)" ]; then
  fail "$backup is not empty; choose a new folder so no earlier backup is overwritten."
fi

[ "$(gh api user -q .login)" = pnilaveni ] || fail "sign in to gh as pnilaveni first."
gh api "repos/$REPO/environments/release" >/dev/null || fail "the release environment is missing."

[ -e "$PUBLIC_KEY" ] && fail "$PUBLIC_KEY already exists; a release key was created before."
if gh variable list -R "$REPO" --json name -q '.[].name' | grep -qx GPG_RELEASE_FINGERPRINT; then
  fail "the GPG_RELEASE_FINGERPRINT variable already exists; a release key was created before."
fi
if gh secret list --env release -R "$REPO" --json name -q '.[].name' | grep -q '^GPG_RELEASE_KEY'; then
  fail "GPG secrets already exist in the release environment; a release key was created before."
fi

# ------------------------------------------------------------------ create the key
umask 077
work="$(mktemp -d)"
export GNUPGHOME="$work/keyring"
mkdir -p "$GNUPGHOME"
cleanup() {
  for home in "$work/keyring" "$work/verify" "$work/restore"; do
    [ -d "$home" ] && GNUPGHOME="$home" gpgconf --kill gpg-agent >/dev/null 2>&1 || true
  done
  rm -rf "$work"
}
trap cleanup EXIT

passphrase="$(head -c 48 /dev/urandom | base64 | tr -d '/+=\n' | head -c 40)"
[ "${#passphrase}" -ge 32 ] || fail "could not generate a passphrase."
with_pass() { printf '%s' "$passphrase" | gpg --batch --pinentry-mode loopback --passphrase-fd 0 "$@"; }

with_pass --quiet --quick-gen-key "$UID_STRING" ed25519 sign 3y
fpr="$(gpg --batch --with-colons --list-secret-keys | awk -F: '/^fpr:/ {print $10; exit}')"
[ "${#fpr}" -eq 40 ] || fail "could not read the new key's fingerprint."

gpg --batch --armor --export "$fpr" > "$work/public.asc"
with_pass --armor --export-secret-keys "$fpr" > "$work/private.asc"
cp "$GNUPGHOME/openpgp-revocs.d/$fpr.rev" "$work/revocation.rev"

# ------------------------------------------------------------------ check it before storing it
printf 'AutoType Express release-key self-test %s\n' "$fpr" > "$work/test.txt"
with_pass --quiet --local-user "$fpr" --armor --detach-sign --output "$work/test.txt.asc" "$work/test.txt"

# Verify the way users and the release workflow do: with only the public key.
mkdir -p "$work/verify"
GNUPGHOME="$work/verify" gpg --batch --quiet --import "$work/public.asc"
GNUPGHOME="$work/verify" gpg --batch --status-fd 1 --verify "$work/test.txt.asc" "$work/test.txt" \
  2>/dev/null | grep -q "VALIDSIG $fpr" || fail "the test signature did not verify with the public key."

# The backup must restore the same key with the generated passphrase.
mkdir -p "$work/restore"
GNUPGHOME="$work/restore" gpg --batch --quiet --import "$work/private.asc"
restored="$(GNUPGHOME="$work/restore" gpg --batch --with-colons --list-secret-keys |
  awk -F: '/^fpr:/ {print $10; exit}')"
[ "$restored" = "$fpr" ] || fail "the private-key backup did not restore the same key."
printf 'restore test\n' > "$work/restore.txt"
printf '%s' "$passphrase" | GNUPGHOME="$work/restore" gpg --batch --quiet --pinentry-mode loopback \
  --passphrase-fd 0 --local-user "$fpr" --detach-sign --output "$work/restore.sig" "$work/restore.txt" ||
  fail "the private-key backup could not sign with the generated passphrase."

grep -q "38710091+pnilaveni@users.noreply.github.com" < <(gpg --batch --list-keys "$fpr") ||
  fail "the key does not carry the maintainer's noreply address."

# ------------------------------------------------------------------ write files, then GitHub
mkdir -p "$backup"
cp "$work/private.asc" "$backup/release-key-PRIVATE.asc"
printf '%s\n' "$passphrase" > "$backup/release-key-PASSPHRASE.txt"
cp "$work/revocation.rev" "$backup/release-key-REVOCATION.rev"
cp "$work/public.asc" "$backup/release-key-public.asc"
printf 'Fingerprint: %s\nUser ID: %s\nCreated: %s\nExpires: 3 years after creation\nRepository: %s\n' \
  "$fpr" "$UID_STRING" "$(date -u +%F)" "$REPO" > "$backup/README.txt"
chmod 600 "$backup"/* 2>/dev/null || true
cp "$work/public.asc" "$PUBLIC_KEY"

gh secret set GPG_RELEASE_KEY --env release -R "$REPO" < "$work/private.asc"
printf '%s' "$passphrase" | gh secret set GPG_RELEASE_KEY_PASSPHRASE --env release -R "$REPO"
gh variable set GPG_RELEASE_FINGERPRINT -R "$REPO" --body "$fpr"
unset passphrase

echo
echo "Release key created and checked. Fingerprint: $fpr"
echo "Public key: $PUBLIC_KEY (commit it through a pull request)."
echo "Backup written to: $backup"
echo "  -> move it to offline storage or a password manager; never commit or share it."
