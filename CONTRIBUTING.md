# Contributing to AutoType Express

Thanks for helping! Bug reports, feature ideas, documentation fixes and code are all welcome.

## Reporting bugs and requesting features

Use the [issue templates](https://github.com/pnilaveni/autotype-express/issues/new/choose).
For bugs, include your Windows version, the AutoType Express version, the application you were
typing into, the settings you used and the relevant lines from
`%APPDATA%\AutoType Express\logs\autotype-express.log`.

Report security vulnerabilities privately, as described in [SECURITY.md](SECURITY.md).

## Development

See [docs/BUILDING.md](docs/BUILDING.md) for setup, the project layout, checks and building.

### How changes get into the repository

AutoType Express is maintained and released from a single account, `pnilaveni`. Every commit
in this repository is authored by that account, and CI rejects anything else (see
[Commit identity policy](#commit-identity-policy)). Because of this, pull requests from other
accounts are **not merged as they are**:

1. Open an issue, or a pull request with your proposed change, so it can be discussed.
2. If it is accepted, the maintainer applies the change in a commit of their own and credits you
   in the commit message body and the changelog (for example "Based on a proposal by @name in
   #12"). Your pull request is then closed with a link to that commit.

Please still include tests where possible and run the checks below, so the change can be taken
over quickly.

```powershell
ruff format src tests scripts
ruff check src tests scripts
mypy
bandit -c pyproject.toml -r src -q
python -m pytest -m "not integration"
```

Update `CHANGELOG.md` under **Unreleased** for user-visible changes.

### Commit identity policy

* Commits and release tags are authored and committed as
  `Poosa Nilaveni <38710091+pnilaveni@users.noreply.github.com>` (the account's private
  noreply address, so no personal email address is published).
* No `Co-authored-by:` or `Signed-off-by:` trailers, and no tool attribution such as
  "Generated with ..." lines from AI coding assistants, in commits or pull requests.
* Release tags are annotated.

The check is `scripts/check_commit_identity.py`. It runs in CI on every push and pull request
(the **Commit identity** workflow, required by the `main` branch rules) and in the release
workflow for the tag. Maintainer setup for a clone:

```powershell
git config user.name "Poosa Nilaveni"
git config user.email 38710091+pnilaveni@users.noreply.github.com
git config core.hooksPath .githooks   # pre-commit, commit-msg and pre-push checks
```

AI coding assistants must be configured not to add attribution (for Claude Code:
`"attribution": {"commit": "", "pr": ""}` in `.claude/settings.local.json`).

Dependency updates are applied by the maintainer (the lock files in `requirements/` are
regenerated with hashes); there are no automated update pull requests. Vulnerability alerts and
`pip-audit` in CI flag dependencies that need updating.

## Guidelines

- Keep the app lightweight: avoid new dependencies unless they are clearly needed. Every
  dependency must be added to `requirements/*.in` and the lock files regenerated with hashes.
- Never touch Qt widgets from a background thread; use signals (see `ui/bridge.py`).
- Do not add networking, telemetry, keyboard hooks or anything that reads what the user types.
- Do not commit built executables, and do not add packers (UPX), obfuscation or antivirus
  workarounds.
- Write user-facing text in plain, short sentences.

## License

By contributing you agree that your contributions are licensed under the
[GNU General Public License v3.0](LICENSE), the license of this project.
