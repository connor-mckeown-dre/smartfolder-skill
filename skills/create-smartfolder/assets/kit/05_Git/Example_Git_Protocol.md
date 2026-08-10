# Example — GIT_PROTOCOL.md for the meta folder

<!-- Contributed by Connor McKeown to the SmartFolder Skill kit, (c) 2026 Paul Hess. CC BY 4.0. -->

**As of [260810].** Adapt and deposit in the folder's meta directory. The root manual carries the four
standing rules (`Example_Root_Git_Section.md`); this carries the procedure behind them, so the root
file stays short and this one absorbs the detail.

Fictionalized: `example-org/example-library` stands in for the real remote, and folder names follow
the kit's conventions.

**Run every command below against the real repository before delivering this file.** An untested
procedure doc is worse than none, because people follow it under pressure.

---

# GIT_PROTOCOL.md — the transport layer, in full

**As of [YYMMDD].** Tier 2. Companion to the transport section of the root manual, which holds the
four rules.

**Remote:** `example-org/example-library` — **private.** Access is granted per person.

## Why git, and what it replaced

The sync folder worked, but it answers no version question: a file sitting in it carries no record of
what it replaced, who changed it, or whether the copy you are holding is current. Git supplies
transport plus history, and in doing so it replaces three things this folder used to maintain by hand:

| Previously maintained | What git supplies |
|---|---|
| Pre-move backup archive | The remote is the backup, continuously, per commit |
| `move-log.csv` | `git log --follow <path>`, attributed and dated |
| Content-hash markers | Every object is content-addressed; `git status` is the verification |

Those artifacts are kept as a record of the pre-git era. **Do not extend them.**

## The topology, and its weak point

| Who | Sync folder | Git | Notes |
|---|---|---|---|
| The owner's main machine | yes | yes | Same directory is both. This machine is the bridge. |
| Local staff | yes | no | Sees files, makes no commits. |
| Remote contributors | no | yes | Clone to a normal local path. |

**The bridge is one machine.** Edits made by a sync-only user reach remote contributors only when the
bridge commits and pushes. Until then the two populations hold different libraries and neither can
tell. Mitigations, cheapest first: run the drift check below on the bridge; move sync-only writers
onto git so the bridge disappears; and **do not** automate the bridge with a scheduled commit, which
produces messages nobody wrote and destroys the history's value.

## A repository inside a sync folder

The sync client races git's writes to the object store and index, and eventually corrupts them. Hide
`.git` from the sync client. On Windows with Dropbox:

```powershell
Set-Content -Path ".git" -Stream "com.dropbox.ignored" -Value 1
```

Verify (must print `1`):

```powershell
Get-Content -Path ".git" -Stream "com.dropbox.ignored"
```

The consequence, stated plainly: **the repository does not travel over the sync layer.** A second
machine syncing this folder gets the files without the history. That is intentional. To get the
repository elsewhere, clone it.

## First-time setup

```bash
git clone https://github.com/example-org/example-library.git
```

Clone to a normal local path, **not** into a sync folder. Then open that folder in a coding-agent
harness; the root manual teaches the assistant the rest.

A machine that already holds the sync copy should work from a separate clone rather than converting
the synced directory. Two sync systems over one directory is the arrangement that breaks.

## The session loop

```bash
git pull --rebase
```

```bash
git status
```

```bash
git add -A && git commit -m "File the 2508 revision, supersede 2504" && git push
```

`--rebase` keeps history linear and avoids a merge commit per session. On a document library the
linear log is the point: it reads as a filing record.

## Drift check

Answers "did someone edit over the sync layer without committing?"

```bash
python _Meta/git_state_check.py check
```

Or, without the script:

```bash
git status --porcelain
```

Empty means the working tree matches the last commit. Any output is uncommitted work: read it before
committing, because it may be someone else's filing pass that deserves its own message rather than
being swept into yours.

## Conflicts

**Markdown** merges. Git marks the region with `<<<<<<<` / `=======` / `>>>>>>>`. Read both sides,
write the correct present state, then:

```bash
git add <file> && git rebase --continue
```

Do not take one side wholesale. Two people editing the same guide have usually each added something
true.

**PDFs, spreadsheets, drawings** do not merge. **Keep both**, rename each to a distinct date-led name,
commit both, and record the collision in the chapter guide. Never use `--ours` or `--theirs`: the
discarded side is a document somebody filed deliberately, and after the conflict resolves nobody goes
looking for it.

**When a conflict is bigger than expected**, stop rather than resolving under pressure:

```bash
git rebase --abort
```

That returns you to where you were before the pull, losing nothing.

## Push rejected

| Message | Cause | Fix |
|---|---|---|
| `Updates were rejected because the remote contains work` | Someone pushed while you worked | `git pull --rebase`, resolve, push again |
| `File ... exceeds ... file size limit` | An excluded large file got staged | Untrack it, confirm `.gitignore` covers it |
| `Permission ... denied` | Wrong account active | Check which account the CLI is using |
| `Authentication failed` | Credential expired | Re-authenticate |

Before a push you are unsure about:

```bash
python _Meta/git_state_check.py preflight
```

## Recovery

Find and restore a previous version:

```bash
git log --follow -- "path/to/file.pdf"
```

```bash
git checkout <commit> -- "path/to/file.pdf"
```

Find when something was deleted:

```bash
git log --diff-filter=D --name-only
```

See the library as it stood on a date, then return:

```bash
git log --until="YYYY-MM-DD" -1
```

```bash
git checkout <commit>
```

```bash
git checkout main
```

That last sequence is how a superseded-source question gets answered honestly: not what the library
says now, but what it said when the decision was made.

## What is excluded, and why

Full reasoning is in the comments of `.gitignore`. Summary:

| Excluded | Why |
|---|---|
| Backup archives in the meta folder | Git history replaces them; large binaries stay in the pack forever |
| The manual-deletion staging folder | Never belongs on a shared remote |
| Licensed material | A remote is redistribution, regardless of repository privacy |
| Lock files, OS noise, sync conflict copies | Not content |

**Never commit confidential records here.** A push makes the mistake permanent in history rather than
correctable by deletion.

---

*Derived surface. Raw documents and the live `git log` win on conflict. Decays when: the remote moves,
the topology changes, sync-only users move onto git, or an exclusion changes. To refresh: ask your AI
assistant to update this protocol.*
