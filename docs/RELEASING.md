# Releasing AutoType Express

Releases are built, signed, verified and published by `.github/workflows/release.yml` when an
annotated version tag is pushed. Signing keys are used only in the protected **`release`**
environment, which needs the maintainer's approval for every run.

## One-time signing setup

Secrets go in **Settings > Environments > release > Environment secrets**; variables go in
**Settings > Secrets and variables > Actions > Variables**. Set `REQUIRE_SIGNING=true` (variable)
so that a release fails instead of publishing anything unsigned.

### Windows: Microsoft Artifact Signing

1. In the Azure portal, create an **Artifact Signing account** (Basic SKU) and complete
   **identity validation** (individual or organization). The certificate shows the validated
   legal name as the publisher.
2. Create a **certificate profile** of type *Public Trust*.
3. Create an app registration (service principal) and give it the role
   **Artifact Signing Certificate Profile Signer** on the account.
4. Variables: `SIGNING_ENDPOINT` (the account's region endpoint, for example
   `https://eus.codesigning.azure.net/`), `SIGNING_ACCOUNT`, `SIGNING_PROFILE`.
   Secrets: `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`.

The workflow signs `AutoTypeExpress.exe` (inside the zip) and the portable EXE, timestamps them,
and fails unless `Get-AuthenticodeSignature` reports *Valid*.

### Windows: Microsoft Store (MSIX)

1. In Partner Center, reserve the app name and open **Product identity**.
2. Variables: `MSIX_IDENTITY_NAME` (*Package/Identity/Name*), `MSIX_PUBLISHER`
   (*Package/Identity/Publisher*, `CN=...`), `MSIX_PUBLISHER_DISPLAY_NAME`
   (*Package/Properties/PublisherDisplayName*).
3. Each release uploads `store-msix` (an unsigned `.msix`) as a workflow artifact. Download it
   from the run and submit it in Partner Center; the Store signs it. It is not attached to the
   GitHub release.

The listing text, privacy policy URL and certification answers are in
[MICROSOFT-STORE.md](MICROSOFT-STORE.md).

CI builds the MSIX with a placeholder identity on every push, installs it with a throwaway
certificate on the runner and runs the app's self-test from the installed package.

### macOS: Developer ID, notarization and stapling

1. Apple Developer Program membership. In **Certificates, Identifiers & Profiles**, create a
   **Developer ID Application** certificate (from a certificate signing request made in
   Keychain Access), then export it with its private key as a `.p12` with a password.
2. In **App Store Connect > Users and Access > Integrations > App Store Connect API**, create a
   **Team key** with the *Developer* role and download the `.p8` (only possible once).
3. Variable: `MACOS_SIGNING_IDENTITY` (for example
   `Developer ID Application: Example Name (TEAMID1234)`).
   Secrets: `MACOS_CERTIFICATE_P12` (base64 of the `.p12`), `MACOS_CERTIFICATE_PASSWORD`,
   `APPLE_API_KEY_P8` (base64 of the `.p8`), `APPLE_API_KEY_ID`, `APPLE_API_ISSUER_ID`.

   ```sh
   base64 -i DeveloperID.p12 | gh secret set MACOS_CERTIFICATE_P12 --env release
   base64 -i AuthKey_XXXXXXXXXX.p8 | gh secret set APPLE_API_KEY_P8 --env release
   ```

The workflow signs every binary with the hardened runtime, notarizes and staples the app, then
signs, notarizes and staples the DMG, and checks both with `stapler validate` and `spctl`.

### Checksums: GPG release key

Run once, signed in to the GitHub CLI as the maintainer:

```sh
bash scripts/create-release-gpg-key.sh "<backup folder outside the repository>"
```

The script:

- creates an Ed25519 signing key, valid for 3 years, for
  `Poosa Nilaveni (AutoType Express release signing) <38710091+pnilaveni@users.noreply.github.com>`.
- refuses to run if a release key already exists, so an existing key is never replaced by
  accident.
- signs a test message and verifies it with only the public key, and checks that the backup
  restores the same key, before storing anything.
- stores the private key and passphrase as `release` environment secrets
  (`GPG_RELEASE_KEY`, `GPG_RELEASE_KEY_PASSPHRASE`). The passphrase is never on a command line or
  in the output.
- sets the `GPG_RELEASE_FINGERPRINT` variable.
- writes the public key to `packaging/release-key.asc`. Commit that file.
- puts a backup with a revocation certificate in the folder you name. That folder must be
  outside the repository and outside cloud-synced folders. Keep the backup offline.

The release workflow:

- checks at the start that the committed public key is the configured key, carries the noreply
  address and stays valid for at least 30 more days.
- signs `SHA256SUMS.txt` (`SHA256SUMS.txt.asc`) in a temporary keyring and verifies the signature
  against the committed public key.
- attaches the public key to the release as `autotype-express-release-key.asc`.
- attests `SHA256SUMS.txt` and every package with GitHub build provenance.

Before the key expires, extend it from the offline backup and commit the updated public key.
If the key is ever exposed, publish the revocation certificate and create a new key.

## Release checklist

1. On a branch: set `__version__` in `src/autotype_express/_meta.py`, date the changelog section
   (`## [X.Y.Z] - YYYY-MM-DD`), and update the README download table and the signing and
   limitations text to match what the release actually contains. Open a pull request; when
   every required check is green, squash-merge it (`main` accepts changes only this way).
2. Tag the merged commit on `main` with the maintainer identity (the pre-push hook checks it).
   Release tags cannot be moved or deleted afterwards, so check the commit first:

   ```sh
   git switch main && git pull --ff-only
   git tag -a vX.Y.Z -m "AutoType Express X.Y.Z"
   git push origin vX.Y.Z
   ```

3. Approve the `release` environment when GitHub asks (Actions > the run > *Review deployments*).
4. The workflow:
   - checks the tag, history, changelog and release key.
   - builds on Windows, macOS (arm64 and x86_64) and Linux (x86_64 and arm64), then signs and
     verifies.
   - creates the release as a **draft**, downloads every file back from GitHub and checks it
     against the signed checksums, the release key and the provenance attestations. Only then
     does it make the release public.

   It stops without publishing anything when:
   - a signing method is only partly configured (some of its secrets or variables are missing).
   - `REQUIRE_SIGNING` is set and any platform or the checksums would be unsigned.
   - a Windows signature is invalid or has no timestamp.
   - the macOS app is not signed with the configured Developer ID, the hardened runtime and a
     timestamp.
   - Apple does not accept the notarization. Apple's log is shown in the run.
   - a downloaded file does not match.

   If it stops after the draft was created, the draft stays private. Delete the draft
   (Releases page > the draft > Delete), fix the cause, then re-run the failed jobs.
5. After publishing, download every file from the release page and check:
   `gpg --verify SHA256SUMS.txt.asc SHA256SUMS.txt`, `sha256sum -c SHA256SUMS.txt`,
   `gh attestation verify <file> --repo pnilaveni/autotype-express`, the Windows signature
   (`Get-AuthenticodeSignature`), and on a Mac `spctl -a -vv` and `xcrun stapler validate`.
6. Test the first launch with default security settings: a browser download on Windows
   (SmartScreen), Safari on a Mac (Gatekeeper, Accessibility prompt) and a desktop Linux PC.
7. Submit the `store-msix` artifact in Partner Center.

## Repository protection

- `main`: changes arrive only through squash-merged pull requests whose required checks
  (commit identity policy, lint and type checks, unit tests, builds and Linux smoke tests)
  pass. Force-pushes, deletion and merge commits are blocked, with no bypass.
- `v*` tags: only repository admins can create them; nobody can move or delete them.
- The `release` environment runs only for `v*` tags and waits for the maintainer's approval.
- Secret scanning with push protection, Dependabot alerts and private vulnerability
  reporting are on. Workflows get a read-only token unless a job asks for more.
