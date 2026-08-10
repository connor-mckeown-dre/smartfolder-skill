# The git-backed integrity species — design notes

<!-- Contributed by Connor McKeown (connor@downeastgreen.com) to the SmartFolder Skill kit,
     (c) 2026 Paul Hess. Prose under CC BY 4.0; the script under MIT. -->

**As of [260810].** Companion to `git_state_check.py`, in the shape of
`04_Generator/GENERATOR_NOTES.md`: the pattern first, the artifact second.

**Provenance.** Pulled out of a real folder that made the switch: a regulatory reference library of
~95 files (markdown guides over PDF authority documents, seven chapters, sanctioned inbox intake,
courtesy lock, no hard gate) that moved from a consumer file-sync product to git on [260810], because
its offshore contributors found the sync client to be more friction than it was worth. Names and
content here are invented; the shapes, the failure modes, and the sequencing are what actually
happened.

## The claim: this is a substrate, not a fourth rung

The kit's escalation ladder reads *no machinery → advisory tripwire (02) → hard gate (03)*, and the
obvious move is to bolt git on as a fourth rung. **That framing is wrong and will produce bad
builds.**

Git is not a stronger posture than the hard gate. It is a **transport and history layer that sits
underneath whichever posture the diagnostic already chose.** A git-backed folder still needs an
enforcement posture, and it can be any of the three:

| Posture | Without git | With git |
|---|---|---|
| No machinery | As-of dates only | As-of dates, plus recoverable history nobody has to maintain |
| Advisory (02) | Tripwire offers, human decides | Same tripwire, plus `git_state_check.py` for the state git introduces |
| Hard gate (03) | SHA1 manifest, scan/bless cycle | Manifest shrinks to content verification; git covers attribution and prior states |

**Read dial 4 unchanged, then ask the transport question separately.** A folder that needed an
advisory posture still needs an advisory posture after it moves to git.

## What git subsumes, and what it does not

Git genuinely replaces three pieces of machinery the skill otherwise builds by hand. This is the real
argument for the species, and it is a mechanical upgrade rather than a preference:

| Hand-built machinery | What git supplies instead |
|---|---|
| Pre-move backup (zip/tar of the tree) | The remote is a continuous backup, per commit, offsite |
| `move-log.csv` | `git log --follow <path>` — every move and rename, attributed and dated |
| Content-hash markers verified against a backup | Every object is content-addressed; `git status` is the verification |

**What it does not touch:** the authored knowledge layer. `_README.md` routers, `_Synthesis.md`,
sidecar summaries, status boards, decision logs, and the root manual are the SmartFolder's actual
value, and git has no opinion about who writes them or whether they are current. A folder that moves
to git and stops writing syntheses has not upgraded, it has become a repository. **The as-of
discipline and the close-the-loop rules carry over untouched.**

## The three caveats, and how each closes

**1. Staleness — "am I holding the current folder?"** Closed by a pull-first rule written into the
root manual (`Example_Root_Git_Section.md`, rule 1) so the *assistant* runs it, not the human. This
slots into the existing close-the-loop discipline rather than adding machinery. It is also the single
highest-value line in the species: a clone that has not pulled is a stale library that looks current,
which is worse than an empty one, because it answers confidently from a superseded document.

**2. Binaries.** PDFs, spreadsheets, and drawings do not diff or merge, and re-generating one in
place buries a copy of every draft in the pack forever. Closed by a **write-once convention** rather
than by fighting it: a new revision gets a new date-led filename and the old one moves to
`Superseded/`. Most SmartFolders already do this for reasons that have nothing to do with git, so the
convention is usually free. Where two clones do commit different versions of one binary, the rule is
**keep both** under distinct names. Never `--ours` / `--theirs`: the discarded side is a document
somebody filed deliberately, and after the conflict resolves nobody goes looking for it.

**3. A repository inside a sync folder corrupts.** If the folder still lives in Dropbox, OneDrive, or
Google Drive, the sync client races git's writes to the object store and index. Closed by hiding
`.git` from the sync client (`git_state_check.py check` warns when this is missing on Windows plus
Dropbox, the one combination it can detect). The consequence is worth stating out loud in the root
manual: **the repository does not travel over the sync layer.** A second machine syncing the folder
gets files without history and must clone instead.

## The residual risk, which the species does not close

**Someone edits a file and never commits.** Git cannot see work that was never staged, so the
repository silently diverges from that person's working folder and every other clone reads stale
content. This is the same risk class the advisory tier already names for direct-edit folders, and it
is not solved by automation: it is a compliance problem wearing a technical costume.

`git_state_check.py check` reports it (UNCOMMITTED / UNPUSHED / BEHIND) and that is all it does, on
purpose. **Resist the obvious fix.** An automated commit-and-push on a timer produces a history of
messages nobody wrote and nobody can read, which destroys the one thing git added over the sync
client it replaced. If a folder needs that, the honest answer is to move its writers onto git rather
than to paper over the fact that they are not on it.

### The bridge problem, in folders that keep both

A folder mid-migration has three populations: people on the sync layer only, people on git only, and
usually one machine that is both. That machine is a **bridge**, and it is a single point of coupling:
sync-layer edits reach the git population only when the bridge commits. Name it during the build
rather than discovering it later. Mitigations, cheapest first: run the tripwire on the bridge machine;
move sync-only writers onto git so the bridge disappears; and *not* automating the bridge, for the
reason above.

## Warranted when

- **Contributors who find the sync client to be friction** — offshore, contract, or
  security-restricted collaborators, and anyone who cannot install it. This is the usual trigger.
- **The folder is mostly text.** Markdown guides, notes, and code diff and merge well.
- **Someone in the population already uses git**, or an AI assistant runs the commands for people who
  do not. This species assumes an agent-driven workflow: it is written for a coding-agent harness
  where the assistant can actually run `pull` / `commit` / `push`, not a chat window.
- **"What did this say when we decided?" is a real question.** Regulatory, contractual, and
  engineering libraries have this; a personal reference folder usually does not.

## Overkill when

- **A single writer on one machine.** Git adds ceremony and answers a question nobody asked. As-of
  dates are enough. This is the most common wrong install.
- **Mostly binaries, revised in place.** A folder of working spreadsheets that are edited and re-saved
  will bloat the pack, and the write-once convention will be ignored because it fights how those files
  are actually used. Keep the sync layer.
- **Non-technical writers with no agent in the loop.** If nobody and nothing runs the commands, the
  repository diverges immediately and silently, and you have traded a merely imperfect sync layer for
  a confidently wrong one.
- **The folder holds licensed or confidential material with no clean split.** A remote is
  distribution. Private repositories scope access by platform permission, not by license terms, and a
  push makes a mistake permanent in history rather than correctable by deletion. If the sensitive
  material cannot be excluded cleanly, do not move the folder.

## What ships in this tier

| Artifact | What it is |
|---|---|
| `git_state_check.py` | The tripwire: `check [--daily]` reports UNCOMMITTED / UNPUSHED / BEHIND; `preflight` scans for oversize and confidential-looking paths before a push |
| `Example_Root_Git_Section.md` | The block deposited into the root manual — four rules the assistant executes unasked |
| `Example_Git_Protocol.md` | The meta-folder procedure: setup, session loop, conflicts, push rejections, recovery |
| `Example_gitignore` | SmartFolder-shaped exclusions, each carrying its reason |
| `Example_gitattributes` | Line-ending normalization for the knowledge layer, binary marking for authority documents |

**Adapt before use.** `git_state_check.py` carries a `SENSITIVE_WORDS` list that must be tuned per
domain: an engineering library full of wiring diagrams should drop `wire`; a legal folder should add
`privileged` and `settlement`. The list is matched as whole tokens with PascalCase split first, after
bare substring matching was tried and rejected — `ein` fires inside `SampleInterconnectionAgreement`,
and a check that cries wolf gets clicked past, which is worse than no check.

## Open questions for the maintainer

Recorded rather than assumed, because they change the shape:

1. **Does this belong in the kit at all, or in a separate skill?** It is the first tier that assumes a
   specific external tool and a coding-agent harness rather than a chat assistant.
2. **Does dial 4 gain a transport question, or does a new dial appear?** The argument above says
   posture and transport are orthogonal, which points to a separate dial. That is a larger change to
   the diagnostic than a new row.
3. **Should the skill offer this proactively, or only on request?** The growth-menu pattern (trigger,
   then offer) fits it well, and the trigger writes itself: a contributor who cannot or will not use
   the sync layer.
