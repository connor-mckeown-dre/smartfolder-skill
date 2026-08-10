#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Connor McKeown (connor@downeastgreen.com)
# Contributed to the SmartFolder Skill kit, (c) 2026 Paul Hess (paul@hess.club).
# Released under the MIT License to match the kit's other scripts; full text in
# the LICENSE file at the kit root.
"""
git_state_check.py - casual, non-blocking git-state tripwire for a git-backed SmartFolder.

Self-contained: drop it in the folder's meta directory and it inspects the repository it sits
inside. Where 02_Advisory/smartfolder_watch.py catches files edited outside the inbox, this catches
the failure git introduces: work that exists on one machine only.

Three states, all invisible without asking, all of which make other clones silently stale:
  UNCOMMITTED  edited but never staged   - exists on this machine only
  UNPUSHED     committed but not pushed  - exists on this machine only
  BEHIND       the remote moved ahead    - this machine is the stale one

Two verbs:
  check [--daily]   report the three states above
                    --daily : run at most once per calendar day (silent if already run today)
  preflight         pre-push scan: oversize files, and paths that look confidential

Design: shells out to git rather than reimplementing it (no dependencies, no plumbing to drift).
Non-blocking by default - it reports and exits, matching the advisory posture. The daily stamp lives
in .git/ because .git is never committed, so the stamp cannot collide across clones.

Exit codes:  0 clean   1 findings   2 cannot run (not a repo, git missing)
"""

import sys, os, re, subprocess, datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent          # meta folder sits one level under the SmartFolder root

# GitHub's published limits. Warn early, because the hard limit rejects the whole push.
WARN_BYTES = 50 * 1024 * 1024
HARD_BYTES = 100 * 1024 * 1024

# ---------------------------------------------------------------------------------------------
# ADAPT THIS LIST to the folder before first use. These are the words that mean "this file does
# not belong in a shared repository" in YOUR domain, and the right list differs per folder: an
# engineering library full of wiring diagrams should drop "wire", a legal folder should add
# "settlement" and "privileged".
#
# Matched as whole TOKENS, not substrings, and PascalCase is split first, so
# "250101_ACH_Batch.pdf" and "BankStatement.pdf" both match while
# "SampleInterconnectionAgreement.pdf" does not. Bare substring matching was tried and rejected:
# "ein" fires inside "sampleinterconnection", and a check that cries wolf gets ignored, which is
# worse than no check at all.
SENSITIVE_WORDS = frozenset((
    "bank", "banking", "routing", "wire", "ach", "remittance", "payable", "payables",
    "payroll", "ssn", "ein", "taxid", "w9", "voided", "statement", "statements",
    "credential", "credentials", "password", "passwords", "secret", "secrets",
))

# Credential material. Matched anywhere in the path, because an extension is not a token.
SENSITIVE_LITERALS = (".env", "id_rsa", "id_ed25519", ".pem", ".p12", ".pfx", ".ppk", ".keystore")

_CAMEL_1 = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_CAMEL_2 = re.compile(r"(?<=[A-Z])(?=[A-Z][a-z])")
_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def path_tokens(rel):
    """Lowercased word tokens of a path, splitting on separators AND PascalCase boundaries."""
    spaced = _CAMEL_2.sub(" ", _CAMEL_1.sub(" ", rel))
    return {t for t in _NON_ALNUM.split(spaced.lower()) if t}


def looks_sensitive(rel):
    low = rel.lower()
    return bool(path_tokens(rel) & SENSITIVE_WORDS) or any(l in low for l in SENSITIVE_LITERALS)


def git(*args, cwd=None):
    """Run a git command. Returns (returncode, stdout). Never raises on git failure."""
    try:
        p = subprocess.run(
            ["git", *args],
            cwd=str(cwd or ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return p.returncode, p.stdout.strip()
    except FileNotFoundError:
        return 127, ""


def repo_root():
    rc, out = git("rev-parse", "--show-toplevel")
    return Path(out) if rc == 0 and out else None


def ahead_behind():
    """(behind, ahead) versus the tracked upstream, or None when no upstream is configured."""
    rc, _ = git("rev-parse", "--abbrev-ref", "@{upstream}")
    if rc != 0:
        return None
    git("fetch", "--quiet")
    rc, out = git("rev-list", "--left-right", "--count", "@{upstream}...HEAD")
    if rc != 0 or not out:
        return None
    parts = out.replace("\t", " ").split()
    if len(parts) != 2:
        return None
    return int(parts[0]), int(parts[1])


def sync_layer_warning():
    """
    Best-effort: on Windows, report when .git is NOT hidden from Dropbox.

    A repository inside a sync folder corrupts when two machines have it open, because the sync
    client races git's own writes to the object store and index. Dropbox honours an NTFS alternate
    data stream named com.dropbox.ignored. Absent means unprotected. Silent everywhere else: this
    check knows only about Dropbox on Windows, and a missing warning is not an all-clear.
    """
    if os.name != "nt":
        return None
    root = repo_root()
    if root is None or "dropbox" not in str(root).lower():
        return None
    try:
        with open(str(root / ".git") + ":com.dropbox.ignored", "r") as fh:
            if fh.read().strip():
                return None
    except OSError:
        pass
    return (".git sits in a Dropbox path and is not marked ignored by Dropbox. Dropbox will sync "
            "git's internals and eventually corrupt them. In PowerShell, from the folder root:\n"
            "        Set-Content -Path \".git\" -Stream \"com.dropbox.ignored\" -Value 1")


def do_check(daily=False):
    root = repo_root()
    if root is None:
        print("git_state_check: not a git repository (or git is not installed).")
        return 2

    stamp = root / ".git" / "smartfolder_last_git_check"
    today = datetime.date.today().isoformat()
    if daily and stamp.exists():
        try:
            if stamp.read_text(encoding="utf-8").strip() == today:
                return 0
        except OSError:
            pass

    rc, porcelain = git("status", "--porcelain")
    if rc != 0:
        print("git_state_check: git status failed; cannot report.")
        return 2
    dirty = [ln for ln in porcelain.splitlines() if ln.strip()]

    ab = ahead_behind()
    behind, ahead = ab if ab else (0, 0)

    if daily:
        try:
            stamp.write_text(today, encoding="utf-8")
        except OSError:
            pass

    findings = len(dirty) + ahead + behind
    warn = sync_layer_warning()

    if findings == 0:
        print(f"check {root.name}: CLEAN - working tree matches the last commit, "
              f"and that commit is on the remote.")
        if ab is None:
            print("  note: no upstream branch is configured, so nothing was compared against a "
                  "remote. Set one with:  git push -u origin <branch>")
        if warn:
            print(f"\n  SYNC LAYER: {warn}")
            return 1
        return 0

    print(f"check {root.name}: {findings} finding(s). Until these are resolved, this machine and "
          f"every other clone are looking at different libraries:")

    if dirty:
        print(f"\n  UNCOMMITTED ({len(dirty)}) - exists on this machine only:")
        for ln in sorted(dirty)[:40]:
            print(f"    {ln}")
        if len(dirty) > 40:
            print(f"    ... and {len(dirty) - 40} more")
        print("    -> read them before committing: this may be someone else's filing pass,")
        print("       which deserves its own commit message rather than being swept into yours.")

    if ahead:
        print(f"\n  UNPUSHED ({ahead} commit(s)) - exists on this machine only:")
        _, log = git("log", "--oneline", "@{upstream}..HEAD")
        for ln in log.splitlines()[:20]:
            print(f"    {ln}")
        print("    -> git push")

    if behind:
        print(f"\n  BEHIND ({behind} commit(s)) - this machine is the stale one:")
        _, log = git("log", "--oneline", "HEAD..@{upstream}")
        for ln in log.splitlines()[:20]:
            print(f"    {ln}")
        print("    -> git pull --rebase   (do this before reading anything else)")

    if ab is None:
        print("\n  NO UPSTREAM: this branch tracks no remote, so nothing you commit leaves this "
              "machine.\n    -> git push -u origin <branch>")

    if warn:
        print(f"\n  SYNC LAYER: {warn}")

    return 1


def do_preflight():
    root = repo_root()
    if root is None:
        print("git_state_check: not a git repository (or git is not installed).")
        return 2

    rc, out = git("ls-files")
    if rc != 0:
        print("git_state_check: git ls-files failed; cannot report.")
        return 2
    tracked = [ln for ln in out.splitlines() if ln.strip()]

    hard, warn, sensitive = [], [], []
    for rel in tracked:
        full = root / rel
        try:
            size = full.stat().st_size
        except OSError:
            continue                      # deleted-but-tracked; git status covers it
        if size >= HARD_BYTES:
            hard.append((rel, size))
        elif size >= WARN_BYTES:
            warn.append((rel, size))
        if looks_sensitive(rel):
            sensitive.append(rel)

    print(f"preflight {root.name}: {len(tracked)} tracked file(s).")
    problems = 0

    if hard:
        problems += len(hard)
        print(f"\n  OVERSIZE - REJECTED BY GITHUB ({len(hard)}):")
        for rel, size in sorted(hard):
            print(f"    ! {rel}  ({size / 1048576:.1f} MB, limit 100 MB)")
        print("    -> add to .gitignore and untrack:  git rm --cached <path>")

    if warn:
        print(f"\n  LARGE - accepted, but bloats every clone ({len(warn)}):")
        for rel, size in sorted(warn):
            print(f"    ~ {rel}  ({size / 1048576:.1f} MB)")

    if sensitive:
        problems += len(sensitive)
        print(f"\n  LOOKS CONFIDENTIAL - check before pushing ({len(sensitive)}):")
        for rel in sorted(sensitive):
            print(f"    ? {rel}")
        print("    -> these matched on filename only, so most are false positives. Read them.")
        print("       Anything genuinely confidential must be removed from history, not just")
        print("       deleted: a push makes it permanent for everyone with access.")

    if problems == 0 and not warn:
        print("  clean - nothing oversize, nothing that looks confidential by name.")
    return 1 if problems else 0


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("check", "preflight"):
        print("usage: git_state_check.py {check [--daily] | preflight}")
        return 2
    if a[0] == "check":
        return do_check(daily="--daily" in a)
    return do_preflight()


if __name__ == "__main__":
    sys.exit(main())
