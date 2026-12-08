---
name: note
description: Look up curated repo knowledge or save material findings, decisions and work state in the Obsidian vault. Use for note questions, "note this", "/note", and /dev checkpoints.
---

# /note

Maintain a curated knowledge base, not a transcript. These are the canonical
note rules; repo CLAUDE.md files point here instead of repeating them.

## 1. Models

- Main session, normally Opus: decides what was established, what is worth
  preserving, and how conflicting evidence should be interpreted.
- Lookup: use the Agent tool with subagent_type `explorer` and model `haiku`.
- Writing: use a fresh `writer` agent (Sonnet).

The Sonnet writer applies established facts and decisions. It may read its
known target files to merge changes safely. Unknown-file discovery and
broader research go to explorer.

Give the worker a bounded task: vault, topic or exact target paths, facts,
sources, environment labels, and intended outcome. Give the writer this
skill's path so it follows these rules. Do not pass the whole transcript.

The worker follows its assigned mode directly; it does not invoke /note
again. New judgments, missing evidence, or material contradictions return
to the main session.

Keep the main session's model unchanged. Do not add an inline skill model
override. If the requested worker/model is unavailable, report it rather
than silently doing all the work on Opus.

## 2. Information directory

Resolve `<information>` with `~/.local/bin/resolve-information "<checkout-root>"` using `~/.claude/rules/knowledge-map.md`. If the resolver fails, report the error and ask for the intended information directory. Never create a vault silently.

Curated note changes use this skill. Artifacts under the vault’s `development_planning/` and `graphify-out/` are managed by their own workflows and do not trigger /note. Resolve their paths using `~/.claude/rules/knowledge-map.md`.

Save note edits locally. For finalized changes, follow the approval workflow in `~/.claude/rules/shell-and-git.md` before committing or pushing to the information repository’s private remote.

## 3. Modes

### Lookup

Use for questions about existing knowledge and the vault-first lookup
required by rules/knowledge-map.md.

1. Explorer searches filenames and relevant sections first.
2. Read only the notes needed to answer the question.
3. Return a concise answer with note paths, supporting evidence and gaps.

Lookup is read-only. Reading a note does not trigger a write, commit,
push, timestamp update or new note.

If later work establishes material new information, handle that separately
through capture.

### Capture

Use for explicit note requests and material new or changed knowledge:

- A decision and its reason.
- A verified finding, root cause, configuration fact or data impact.
- A meaningful change to an effort's state, next step or blocker.
- A deferred follow-up that must survive the session.

Skip unchanged confirmations, routine tool results, repeated explanations
and detail already preserved elsewhere.

Collect related changes into one batch per subject/checkpoint. During
/dev, nested skills return note changes to /dev; /dev invokes /note once
for that checkpoint.

Do not postpone a checkpoint needed to recover work before a long operation
or handoff. Do not write after every tool call.

An explicit /note requests an accurate update, not artificial changes.
If the note already contains the information, return `unchanged`.

### Maintenance

Use for an explicit update to special vault files, including private
Mistakes.md and Mistakes History.md.

Receive exact paths and established changes. Preserve the file's existing
purpose and format; do not impose the topic-note template, hubs or tags.

A maintenance update does not recursively trigger capture or another
mistake record.

## 4. Topic-note rules

- One note per subject, with a Title Case filename and title. Search for
  an existing subject before creating one. Never use a Jira key as the
  title; keys belong in source references.
- Reuse existing lowercase kebab-case tags. Add tags only as scope grows.
- Shape:
  - `tags:` frontmatter
  - `# <Topic>`
  - `## Flow` when useful
  - `## Decisions`
  - `## Findings`
  - `## Open`
  - `## Links`
- Decisions, findings and open-work bullets carry a YYYY-MM-DD date and
  a source: file:line, commit, PR URL, table/question, ticket or scratch
  path. Never invent a source or line number.
- Mark assumptions `(assumed)`. Unmarked claims must be verified.
- Environment-dependent facts carry `(prod)`, `(uat)`, `(staging)`,
  `(all envs)` or `(env not checked)`.
- Separate what code implements from what an environment actually runs.
  Different environments can have different values; record each with
  its source instead of treating that as a contradiction.
- When work traces a flow, maintain numbered steps:
  `<component/actor> → <what happens> (<source>)`.
  Replace obsolete steps instead of appending competing dated flows.
- Under Open, keep one current entry per unfinished effort: state, next
  step, blocker, branch/worktree or PR, and relevant scratch/ticket link.
  Update it in place. When resolved, move the outcome into Decisions or
  Findings and remove the Open entry.
- Merge with existing facts. Do not duplicate a decision because another
  session rediscovered it. Update or retire facts that changed.
- Link detailed evidence in code, git history or scratch instead of
  copying it. Skip chit-chat and dead ends.
- Never write customer PII, secrets, credentials, tokens or raw query
  rows. Use aggregates and safe references.

### Hubs

A topic's Links section ends with:

`- Up: [[<Hub>]]`

The hub lists:

`- [[<Topic>]] — <one-line description>`

Create a hub only with its first note. Index.md lists hubs only. Update
the hub/index only when membership actually changes.

## 5. Write transaction

The Sonnet writer performs one transaction for the batch. Use literal,
properly quoted paths; follow the existing shell rules.

1. Serialize writes to this vault. Resolve its absolute Git common
   directory and acquire a cooperative `note-write.lock` directory there
   using mkdir. Record the owner. If it already exists, return `busy`;
   do not delete another writer's lock or repeatedly poll it.

2. Inspect Git status and any existing Git operation. Preserve unrelated
   work. Do not broadly stash, reset, clean or overwrite changes to make
   the transaction proceed.

3. Read the target files and apply the local batch. If evidence is missing or a material contradiction prevents the edit, return it to the main session.

4. Inspect the changed files and report the batch to the caller. If nothing changed, return `unchanged`. Release the lock and owner metadata created by this invocation on every exit.

5. For finalized changes, the main session asks the user once for completion and approval to commit and push the named batch. Hold no note lock while waiting. After approval, reacquire the lock and recheck the exact scope and Git state. Stage only the approved paths with `git -C "<information>" add -- <paths>` and commit only those paths with `git -C "<information>" commit --only -m "<message>" -- <paths>`.

6. Check the scoped commit and outgoing commits against the current upstream before pushing to the private remote. If unrelated commits would be included or the push cannot fast-forward, keep the local commit and report why it has not been pushed. Follow the shared Git permissions. On every exit, release only the lock and owner metadata this invocation created.

This lock coordinates cooperating /note writers. It does not replace Git
status checks or protect against unrelated external writers.

## 6. Result

Return:

- `updated`, `unchanged`, `busy` or `blocked`;
- changed note paths and a short description of the material changes;
- whether changes are uncommitted, committed locally or pushed.

For a standalone request, answer briefly with the lookup result or note
path and changes. When called by /dev or another workflow, return the
result to that caller so it can finish its own response.

Never claim the backup succeeded when the push failed.