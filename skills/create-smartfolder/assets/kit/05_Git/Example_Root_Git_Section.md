# Example — the transport section deposited into the root manual

<!-- Contributed by Connor McKeown to the SmartFolder Skill kit, (c) 2026 Paul Hess. CC BY 4.0. -->

**As of [260810].** Adapt and paste into the root `CLAUDE.md` (and the byte-identical `AGENTS.md` in
the dual profile). Placement matters: it goes **immediately before the navigation section**, because
navigating a stale clone wastes everything that follows. Add `git pull --rebase` as step 0 of the
navigation list.

Fictionalized. `example-org/example-library` stands in for the real remote.

---

## Git is the transport (as of [YYMMDD])

This library is a git repository pushed to a **private** remote, `example-org/example-library`. Git
carries the files between machines and holds the version history. The sync folder still holds the
library for people who work that way; git is what remote contributors use, and it is what makes
"which version is current" a question with an answer rather than an assumption.

**The assistant runs git, not the human.** Everyone working here is expected to know the library, not
the tool. If you are the assistant in this folder, the four rules below are yours to execute without
being asked.

### 1. Pull before you read. Every session, no exceptions.

```bash
git pull --rebase
```

Run it before reading a guide, answering a question, or opening a raw document. A clone that has not
pulled is a **stale library that looks current**, which is worse than an empty one: it answers from a
superseded document and gives no sign anything is wrong. If the pull fails, say so and stop. Do not
answer from the stale copy.

### 2. Commit and push before you finish.

A filing pass that is not pushed exists on one machine only. Every session that changed a file ends
with a commit and a push, in the same breath as the close-the-loop checks.

Commit messages name the library action, not the file operation. `File the 2508 revision, supersede
2504` beats `add pdf`. The commit message is the move log now.

### 3. Binaries are write-once.

Git cannot merge a PDF, and re-saving one in place buries a copy of every draft in the repository.
This costs nothing extra here, because the naming convention already forbids it: a new revision gets
a new date-led name and the old one moves to `Superseded/`. Never re-save a PDF, spreadsheet, or
drawing over its own filename.

If two people commit different versions of the same binary and git reports a conflict, **keep both**
under distinct dated names and record the collision in the chapter guide. Never resolve a binary
conflict by picking a side: the losing file is a document someone filed on purpose.

### 4. Check before you push.

Confirm, every push:

- **Nothing confidential.** [Adapt this line to the folder: name the category that must never reach a
  remote, and say why it has no reason to be here in the first place.]
- **Nothing licensed that cannot be redistributed.** A remote is distribution. A private repository
  scopes access by platform permission, not by license terms.
- **Nothing over 100 MB.** The host rejects the whole push and the error is opaque.

`.gitignore` records what is excluded and why, in comments. `[meta folder]/GIT_PROTOCOL.md` holds the
full procedure: setup, conflict handling, recovery, and what to do when a push is rejected.

### The failure this does not prevent

Someone edits a file, never commits, and every other clone runs on stale content. Git cannot see work
that was never staged. That is the one risk the transport does not close, and it is why rules 1 and 2
are the assistant's job rather than the human's. `[meta folder]/git_state_check.py check` reports it.

---

## Also amend these sections, if the folder has them

Moving to git makes several standard sections wrong. Rewrite them state-first rather than appending a
dated note, per the write-forward rule:

| Section | What changes |
|---|---|
| **Intake / inbox** | The courtesy lock now warns *ahead* of a collision; git catches it *after*. Both are worth keeping — a conflict across thirty renamed files costs far more to untangle than a lock somebody respected. |
| **Integrity machinery** | Git supplies attribution, recoverable prior states, and detection of changes made outside the inbox path. If a hard gate was specified but unbuilt, say so and **reassess its trigger**: the remaining gap is content verification, which git does not address. |
| **Deletion & staging** | History makes a file recoverable; it does not make deletion safe, because recovery requires knowing something went missing. The never-delete rule stands. Note that the staging folder is excluded from the repository, so staging a file removes it from every other clone at the next pull. |
| **Close the loop** | Commit and push becomes the final step. It is the one most likely to be skipped, and skipping it makes the rest worthless. |
| **Navigation** | `git pull --rebase` becomes step 0. |
| **Orientation / file map** | Add the protocol doc; mark which folders are excluded from the repository. |
