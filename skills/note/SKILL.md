---
name: note
description: Write or update a curated topic note in the Obsidian vault for the current repo (~/julo/information/ or ~/personal/information/). Use when the user says "note this", "save this to notes", "/note", asks what the notes say about a topic, when something is decided, confirmed or found, and when /dev records a decision or stage.
---

# note

The vault is a curated knowledge base, read in Obsidian. Not a transcript. These are the only
copy of the note rules; repo `CLAUDE.md` files just point here.

Every note change goes through this skill, which commits and pushes the vault. There is no timed
auto-sync, and notes are not edited in Obsidian.

## Vault

By the working directory's location:

- `~/julo/*` → `~/julo/information/`
- `~/personal/*` → `~/personal/information/`
- anywhere else → ask which vault.
- Vault folder missing → stop and say so. Never create it silently.

## Rules

- **Read before work**: before work on a topic or any lookup, search the vault first
  (`~/.claude/rules/knowledge-map.md`, "Vault first"). For a lookup outside both trees, search both vaults.
- **Write back what a lookup found**: info found outside the vault (code, MCP, docs) goes into
  its note in the same turn, so the next lookup hits the vault.
- **Write on your own** whenever something is decided, confirmed, or found (root cause, data
  impact, config fact, deferred follow-up). Don't wait to be asked; `/note` forces a write.
- **One note per subject**, named in Title Case by what it is.
  Never name or title a note by Jira key; keys appear only inside source refs. Append to an
  existing note; never make a duplicate.
- **Hubs** group subjects. Each note ends with
  `- Up: [[<Hub>]]` under `## Links`; each hub lists its notes as `- [[<Topic>]] — <one line>`.
  Make a hub only once it has a note. `Index.md` lists hubs only.
- **Shape**: `tags:` frontmatter (lowercase kebab: squad, repo/service, system, area, e.g.
  `tags: [colcoms, mvp, otp, security]`; reuse existing tags before inventing; add tags as scope
  grows), `# <Topic>`, then `## Flow` (optional), `## Decisions`, `## Findings`, `## Open`, `## Links`.
- **Flow**: how the subject works end to end, as numbered steps, each
  `<component/actor> → <what happens> (file:line / service / table)`. Write it whenever a lookup
  traced a flow; keep it current — replace steps that changed rather than appending dated bullets.
- **Bullets**: each dated `YYYY-MM-DD`, with its source (file:line, PR URL, Metabase
  question/table, Jira key, `.scratch/` path). Link related notes with `[[Note Title]]`.
- **Environment**: a fact that can differ by env (config value, feature flag, deployed version,
  host, data) carries `(prod)`, `(uat)`, `(staging)` or `(all envs)`; unknown → `(env not checked)`.
  Envs differing is not a conflict: one bullet per env value, each with its source. Code shows
  what the code does; what an env runs comes from its config, deploy or flag — code vs one env
  disagreeing → record both, labelled.
- **In-progress work** is recorded too. Under `## Open`, one dated bullet per unfinished
  effort/ticket: state, next step, blocker, open PRs/branches, link to the `.scratch/` map or
  ticket. Update it when state changes; when resolved, move the outcome to
  `## Decisions`/`## Findings` and drop the Open bullet.
- **Curated**: skip chit-chat, dead ends, and detail already in code, git history or
  `.scratch/` — link to it. A ticket's working notes still get their decisions and state
  summarized here.
- **Never** write customer PII, secrets, tokens, keys, or raw query rows. Aggregates only.
- Mark assumptions `(assumed)`. Only verified facts go in unmarked.

## Steps

1. Resolve the vault (above), then get the latest copy:
   `git -C <vault> pull --rebase --autostash`. Pick the subject from the args or the current work.
2. Read `<vault>/<Topic>.md` if it exists; else create it in the shape above.
3. Add what this session settled since the note was last updated. Merge into existing bullets
   instead of repeating them; strike or update facts that changed.
4. New note → `- Up: [[<Hub>]]` under `## Links`, listed in that hub (create the hub and add it
   to `Index.md` if missing).
5. Commit in the vault, pull again (catches commits pushed while writing), then push to its
   private backup repo (`origin`, set up by the user):
   `git -C <vault> add -A && git -C <vault> commit -m "<Topic>: <what changed>" && git -C <vault> pull --rebase && git -C <vault> push`.
   Rebase conflict → `git -C <vault> rebase --abort`, then stop and show the conflicting files;
   never resolve by guessing. Pull or push fails → say so with the error; the commit stays local.
6. Reply with the note path and the bullets added, nothing more.
