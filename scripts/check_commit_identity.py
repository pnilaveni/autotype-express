"""Reject commits, tags and pull requests that do not use the maintainer's identity.

AutoType Express is maintained from one GitHub account. Every commit must be authored and
committed as that account's private noreply address, and no commit or pull request may carry
co-author trailers or tool attribution (for example "Generated with ..." lines added by AI
coding assistants). GitHub's own web-flow committer is accepted for commits that GitHub creates
on the maintainer's behalf (web edits and pull-request merges).

Usage:
    python scripts/check_commit_identity.py --range BASE..HEAD   # commits in a range
    python scripts/check_commit_identity.py --all                # every commit from HEAD
    python scripts/check_commit_identity.py --tag v2.2.0         # an annotated release tag
    python scripts/check_commit_identity.py --current-identity   # pre-commit hook
    python scripts/check_commit_identity.py --message-file FILE  # commit-msg hook
    python scripts/check_commit_identity.py --text-env PR_BODY   # text in an env variable

Exit status 0 when everything complies, 1 otherwise (each problem is printed).
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess  # nosec B404 - runs git with fixed arguments
import sys
from dataclasses import dataclass
from pathlib import Path

MAINTAINER_NAME = "Poosa Nilaveni"
MAINTAINER_EMAIL = "38710091+pnilaveni@users.noreply.github.com"
GITHUB_WEB_FLOW_EMAIL = "noreply@github.com"  # commits GitHub creates for the signed-in maintainer

# Lines that credit someone or something other than the maintainer.
FORBIDDEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("co-author trailer", re.compile(r"^\s*co-authored-by\s*:", re.I | re.M)),
    ("sign-off trailer", re.compile(r"^\s*signed-off-by\s*:", re.I | re.M)),
    ("AI assistant address", re.compile(r"noreply@anthropic\.com|noreply@openai\.com", re.I)),
    (
        "tool attribution",
        re.compile(
            r"generated (with|by)\s+\[?\s*(claude|codex|chatgpt|openai|copilot|gemini|cursor|"
            r"devin|aider|an? ai\b)",
            re.I,
        ),
    ),
    ("tool attribution", re.compile(r"\bclaude\.(ai|com)/(code|claude-code)\b", re.I)),
)


@dataclass(frozen=True)
class Commit:
    sha: str
    author_name: str
    author_email: str
    committer_name: str
    committer_email: str
    message: str


def message_problems(text: str) -> list[str]:
    """Attribution lines found in a commit message, PR title or PR body."""
    problems = []
    for label, pattern in FORBIDDEN_PATTERNS:
        for match in pattern.finditer(text):
            line = text[: match.end()].rsplit("\n", 1)[-1] + text[match.end() :].split("\n", 1)[0]
            problems.append(f"{label}: {line.strip()!r}")
    return problems


def identity_problems(commit: Commit) -> list[str]:
    problems = []
    if commit.author_email.lower() != MAINTAINER_EMAIL or commit.author_name != MAINTAINER_NAME:
        problems.append(
            f"author is {commit.author_name} <{commit.author_email}>, "
            f"expected {MAINTAINER_NAME} <{MAINTAINER_EMAIL}>"
        )
    committer = commit.committer_email.lower()
    if committer not in (MAINTAINER_EMAIL, GITHUB_WEB_FLOW_EMAIL):
        problems.append(
            f"committer is {commit.committer_name} <{commit.committer_email}>, "
            f"expected {MAINTAINER_NAME} <{MAINTAINER_EMAIL}>"
        )
    return problems


def commit_problems(commit: Commit) -> list[str]:
    return identity_problems(commit) + message_problems(commit.message)


def _git(*args: str) -> str:
    return subprocess.run(  # nosec B603 B607 - fixed git command, no shell
        ["git", *args], check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


_SEP, _END = "\x1f", "\x1e"


def read_commits(rev_args: list[str]) -> list[Commit]:
    fmt = _SEP.join(["%H", "%an", "%ae", "%cn", "%ce", "%B"]) + _END
    out = _git("log", f"--format={fmt}", *rev_args)
    commits = []
    for record in out.split(_END):
        record = record.strip("\n")
        if record:
            sha, an, ae, cn, ce, body = record.split(_SEP, 5)
            commits.append(Commit(sha, an, ae, cn, ce, body))
    return commits


def tag_problems(tag: str) -> list[str]:
    kind = _git("cat-file", "-t", f"refs/tags/{tag}").strip()
    if kind != "tag":
        return [f"{tag} is a lightweight tag; release tags must be annotated"]
    fmt = _SEP.join(["%(taggername)", "%(taggeremail:trim)", "%(contents)"])
    name, email, contents = _git("for-each-ref", f"--format={fmt}", f"refs/tags/{tag}").split(
        _SEP, 2
    )
    problems = []
    if email.lower() != MAINTAINER_EMAIL or name != MAINTAINER_NAME:
        problems.append(
            f"tagger is {name} <{email}>, expected {MAINTAINER_NAME} <{MAINTAINER_EMAIL}>"
        )
    return problems + message_problems(contents)


def current_identity_problems() -> list[str]:
    problems = []
    for var in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
        ident = _git("var", var).strip()
        name, _, rest = ident.partition(" <")
        email = rest.split(">", 1)[0]
        if email.lower() != MAINTAINER_EMAIL or name != MAINTAINER_NAME:
            problems.append(
                f'{var} is {name} <{email}>; run: git config user.name "{MAINTAINER_NAME}" '
                f"&& git config user.email {MAINTAINER_EMAIL}"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--range", help="commit range, e.g. BASE..HEAD")
    group.add_argument("--all", action="store_true", help="every commit reachable from HEAD")
    group.add_argument("--tag", help="annotated tag to check")
    group.add_argument("--current-identity", action="store_true")
    group.add_argument("--message-file", type=Path)
    group.add_argument("--text-env", help="name of an environment variable holding text")
    args = parser.parse_args(argv)

    problems: list[str] = []
    checked = ""
    if args.range or args.all:
        commits = read_commits([args.range] if args.range else ["HEAD"])
        for commit in commits:
            problems += [f"{commit.sha[:12]}: {p}" for p in commit_problems(commit)]
        checked = f"{len(commits)} commit(s)"
    elif args.tag:
        problems = tag_problems(args.tag)
        checked = f"tag {args.tag}"
    elif args.current_identity:
        problems = current_identity_problems()
        checked = "the configured Git identity"
    elif args.message_file:
        text = args.message_file.read_text(encoding="utf-8")
        text = "\n".join(line for line in text.splitlines() if not line.startswith("#"))
        problems = message_problems(text)
        checked = "the commit message"
    else:
        problems = message_problems(os.environ.get(args.text_env, ""))
        checked = args.text_env

    if problems:
        print(f"Identity policy violations in {checked}:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        print(
            "Only the maintainer identity may author commits, and no co-author or tool "
            "attribution lines are allowed. See CONTRIBUTING.md.",
            file=sys.stderr,
        )
        return 1
    print(f"OK: identity policy satisfied ({checked}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
