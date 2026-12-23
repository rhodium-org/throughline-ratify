# throughline-ratify

A full-screen, **htop-style** terminal cockpit for working through the
[throughline](https://github.com/rhodium-org/throughline) requirement items that
await human ratification — one item at a time, with colour and glyphs carrying the
semantic weight so your eye lands on the actionable rows first.

It is **compose-aware**: on a project that declares `[[sources]]`, which `tl`
composes, it grounds each item over the *composed union*, so an item whose grounding
chain reaches a root only through a borrowed source counts as grounded — never
orphaned. Writes only ever land on your own consumer registers; a composed source
stays read-only.

```
 throughline-ratify │ my-service                               composed │ 2 source(s)
 queue: ● 3 proposed  ◉ 2 ready  ⚠ 1 ungrounded  ⚑ 0 ambiguous  ◌ 0 draft   (6 shown)
 ▸ ● SR-0007  Rate-limit the login endpoint    │ ● SR-0007  system_requirement
   ◉ SR-0008  Store audit events append-only   │   status: proposed
   ⚠ SR-0011  Redact PII from logs             │
                                               │   ✓ ready to ratify (proposed → ratified)
                                               │   grounded: ✓   ambiguous: no
                                               │   links
                                               │     derives_from → asvs:V7.1.1  "..."
 j/k:move  r/↵:ratify  x:reject  a:all  /:filter  R:reload  ?:help  q:quit
```

## Install

```bash
uv tool install --python 3.13 --managed-python throughline-ratify --with-executables-from throughline
```

`--managed-python` has uv use its own build of Python rather than the operating
system's, so an OS Python upgrade does not break the install;
`--with-executables-from throughline` puts `tl` on your `PATH` beside it. Get uv
from [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/).
If you use pipx instead: `pipx install --include-deps throughline-ratify`.

Already installed throughline itself with `uv tool install`? Then `tl` is on
your `PATH` already, and uv will not install it twice (`Executables already
exist: throughline, tl`): leave out `--with-executables-from throughline`, as
in `uv tool install --python 3.13 --managed-python throughline-ratify`.

This pulls in `throughline`, so the `tl` CLI comes along too; it composes a
project's sources itself.

Linux, macOS and Windows. On Windows the install also brings `windows-curses`,
the build of the `curses` library the cockpit is drawn with, which Python on
Windows does not include; nothing extra to do. Windows Terminal, PowerShell and
the Command Prompt all work. If an install from before 0.12.5 fails with
`No module named '_curses'`, `pipx upgrade throughline-ratify` fixes it.

### If `tl-ratify` says `bad interpreter` after a Python upgrade

A tool installed with pipx (or into any virtual environment) runs on the Python it
was installed with. When your operating system upgrades its Python and removes the
old one, every command in that environment fails before any of its code runs, with
`bad interpreter` or `No module named ...`. Your graphs are fine; the environment has
to be rebuilt on the new Python:

| Installed with | Rebuild with |
|---|---|
| pipx | `pipx reinstall-all --python python3` (or the new Python's full path) |
| pipx, when `pipx` itself is broken too | `uvx pipx reinstall-all --python python3` |
| uv | `uv tool install --reinstall --python 3.13 --managed-python throughline-ratify --with-executables-from throughline` |

An install made with uv's `--managed-python` does not hit this: the operating system
does not touch the Python uv manages. `tl doctor` (throughline releases after 6.0.0) says
which Python runs `tl` and how it was installed.

## Use

From anywhere inside a throughline project (it walks up to find `throughline.toml`):

```bash
tl-ratify                    # open the cockpit
tl-ratify -C path/to/project # point at a specific project
tl-ratify -C ../apps -C ../standards  # choose among the graphs beneath several paths
tl-ratify --by alice         # record a specific ratifier on sign-off
tl-ratify --as senior        # sign in a role the graph declares under [ratify.roles]
tl-ratify --list             # print the worklist (no TUI) — good for CI/pipelines
tl-ratify --list --all       # widen: also show ratified and dead (rejected/tombstoned) items
tl-ratify --list --all --sort signed  # read back what you just signed, newest signature first
tl-ratify --summary          # on exit, print an account of everything you decided
tl-ratify --summary out.txt  # …or write it to a file
```

### Leaving with a record of what you decided

A sitting scatters its evidence one field at a time across dozens of item files,
so answering *"what did I just accept, and why did that one get rejected?"* means
reading a diff. `--summary` keeps a running account instead and renders it once
the full-screen view has closed — so it can be redirected, pasted into the commit
that carries the decisions, or sent to someone who was not there:

```text
tl-ratify session summary
=========================

Project  : throughline-ratify
Scope    : local graph
Ratifier : Ada Lovelace
Ended    : 2026-07-31 07:12:44 BST

Decisions taken (3), in the order taken:

  1. ratified     SR-0021
     A session summary of every decision taken

  2. agreed       SR-0009
     Ground each item over the composed union
     status moved, no signature taken: draft -> approved

  3. rejected     SR-0018
     Colour the queue by grounding depth
     reason: superseded by the concern ranking
     dependents made suspect: SR-0019, SR-0020

Tally: 1 ratified, 1 agreed, 1 rejected

Items: SR-0021, SR-0009, SR-0018
```

The last line is a commit trailer, so the sitting turns straight into the commit
that records it. Where the assistant moved an item through intermediate statuses
on your behalf, the entry names the route it walked; where a rejection cascaded
suspicion, it names the dependents. A sitting in which you decided nothing writes
nothing — browsing never leaves an empty artefact behind. The report only ever
names the ratifier the sitting already recorded, and it *describes*: the items
themselves remain the only source of truth.

### What the detail pane shows

The pane on the right is the one place a person reads an item in order to sign
it, so it shows everything the signature covers. Below the text and rationale it
lists every attribute the item carries, in the order its file holds them, and
marks with `✓` the ones the project's schema declares normative: a later change
to one of those breaks the signature, exactly as `tl ratify` warns at the command
line. A value written on several lines is read on several lines. The header line
says `non-normative` or `derived` where the item departs from the default, since
the fingerprint reads both flags. Only the ratification record itself (`ratified_by`,
the fingerprint and the signed content) is left out: the readiness line above the
text already says whether the item is signed and by whom.

### Keys

| Key | Action |
| --- | --- |
| `j` / `↓`, `k` / `↑` | move |
| `g` / `G`, PgUp / PgDn | jump / page |
| `r` / `Enter` | ratify the selected item (with confirm); on a stale one, accept the wording that has changed since it was signed. An item past ratified (`implemented`, `verified`) is signed where it stands, its status untouched. A draft is refused: agree it with `p` or delete it with `D`. On a proposed deletion, sign the deletion record: the item is retired and everything grounded on it is marked suspect |
| `p` | agree the selected draft: move it to the status throughline names for it, taking no signature; `r` signs it after |
| `D` | delete the selected draft, after a reason and a confirmation; the file stays as a tombstone |
| `x` | reject (invalidate) the selected item, cascading suspect to dependents |
| `a` | toggle the wide view — also show already-ratified and dead (rejected/tombstoned) items |
| `s` | cycle the sort: concern (default) → roots↓ (shallowest first) → leaves↑ (deepest first) → signed↓ (newest signature first; with `a`, reads back what you just signed — undated signatures follow, never-signed items come last) |
| `/` | filter by uid or title |
| `R` | reload the graph from disk |
| `?` | help |
| `q` | quit |

The footer names the keys in words where the screen is wide enough, about 95 columns. On a narrower screen, 80 columns for instance, it names each by a symbol instead (`↕` move, `✓` ratify, `✗` reject, `⇥` detail pane, `∀` all, `⇅` sort, `⌕` filter, `↻` reload) and keeps `?:help` and `q:quit` in words. Below about 62 columns it leaves some keys out, reload first; they still work, and `?` lists every key with its symbol. The help is longer than most terminals are tall, so it scrolls: `j`/`k` or the arrow keys move a line, PgUp/PgDn or the space bar a screenful, `g`/`G` to either end, and `q`, `Esc` or `?` closes it.

The cockpit watches the graph's files while it is open. If something else changes them, it reloads by itself and says so, and it never signs, rejects or unlinks over a change it has not shown you: the action is refused, the graph is reloaded, and you repeat the key once you have read the item as it now stands. If the graph cannot be read for a moment (a file caught half-written, a checkout in progress), the cockpit stays up, says why, signs nothing, and tries again every couple of seconds until it can. If the graph's folder is removed altogether, the cockpit closes it: you go back to the list of graphs if you picked it from one, and otherwise the program prints one line naming the graph and exits with a non-zero status. Either way it says so if a key you had just pressed wrote nothing. Decisions you had already taken are on disk, and in the `--summary` if you asked for one.

### A path that holds more than one graph

Point `tl-ratify` at a tree that holds several graphs (`tl-ratify -C .` at the root of a repository with an anchor graph and one per component) and it lists them, each with how far it has been signed off: `✓` and `all done` where every item is ratified, otherwise the percentage left to ratify (`no items` where there is nothing to sign yet). `Enter` opens the highlighted graph, `q` leaves. `s` cycles the order: path (default) → outstanding (most items awaiting a signature) → recent (last changed) → name → items (most items). `I` reverses the order in force, and the arrow beside its name says which way it runs. A graph that cannot be read comes last in the outstanding, recent and items orders, whichever way they run. `R` reloads the list from disk: it searches the path again, so a graph added or removed since you started shows up, and reads every figure again. The list also watches the graphs it shows: when the files of one change, its row is read again within a couple of seconds and the screen says so. It does not search for new graphs by itself, so a graph added beneath the path appears when you press `R`.

In a graph opened from that list, `q` goes back to the list instead of ending the program, and the footer says `q:projects`. The list comes back with the highlight on the graph you just closed and its figure read again, so the next graph is one key away. The full-screen view stays up throughout: while a graph is being opened it says which one, and your shell is not shown until you leave. `q` on the list, or `Ctrl-C` anywhere, ends the program. With `--summary`, a sitting that took decisions in more than one graph gets one account for each, in the order you opened them, all in the one file.

While it searches the paths you gave, a line on the terminal says which path, how many directories it has looked in and how many graphs it has found. Each graph's figure is kept in `tl-ratify/assessments` beside your favourites, so a graph is read again only when its own files change; the first run over a large tree reads every graph, later runs only what moved. `R` reads every graph afresh.

A graph you pick that will not open — an older on-disk format that needs `tl migrate`, a source that cannot be reached, a role it needs you to name with `--as` — brings the list back with the reason, so you can pick another. A graph that cannot be read says so on its row, and the reason shows above the list while it is highlighted.

Without a terminal to ask on (`--list`, or output piped), an ambiguous path is refused, with the `-C` command that selects each graph.

Give `-C` more than once to choose among the graphs beneath every path in one sitting: each path is resolved as a single one would be, the graphs are listed together, each once, and labelled from the directory the paths share. `R` searches beneath every path again. A path that reaches no graph is refused by name.

`f` marks the highlighted graph as a favourite (a `★` on its row), or unmarks it. Favourites are kept between runs in a file of your own, `tl-ratify/favourites` under `$XDG_STATE_HOME` (`~/.local/state` by default; `%LOCALAPPDATA%` on Windows), one graph root per line; nothing is written into any project. `v` switches the list between your favourites, every graph found and the graphs not yet favourites. `/` filters the list to the graphs whose name or path contains what you type, ignoring case, within the view in force; Escape keeps the filter you had, and an empty one clears it. The list opens on your favourites when any of the graphs found is one, and the header names the view and how many of the graphs it shows.

### Deletions

Since throughline 4.1.0, `tl delete` leaves a *proposed* tombstone: the item is
still live scope until a human ratifies the deletion. The cockpit lists it among
the proposals with `☠ deletion:` before its title, and the pane shows the
deletion record the signature is taken over, in the lines `tl ratify` prints —
the reason, the day, the status the item held, the content retired, whose
acceptance the deletion undoes, and the items grounded on it. The confirmation
names those items, because ratifying the deletion retires the item and marks
every one of them suspect; a dependent whose lifecycle allows no move to suspect
is named afterwards as left unflagged, never dropped. `--list` marks the row
`deletion`.

### Concerns

Every row is classified by the one thing you most need to know about it:

| Glyph | Concern | Meaning |
| --- | --- | --- |
| ● | proposed | AI-proposed, awaiting a human's accountability — including a proposed deletion, marked `☠ deletion:` in the row |
| ◉ | ready | unsigned and past proposal (e.g. `implemented`) — needs a signature, which is taken where the item stands |
| ↺ | stale | signed off, but the wording has changed since — the signature no longer covers it |
| ◌ | draft | neither signed nor counted: agree it (`p`) or delete it (`D`) — only where a project keeps a draft status apart from `proposed`; throughline 5.0 ships none |
| ⚠ | ungrounded | reaches no root — link it upward before sign-off |
| ⚑ | ambiguous | flagged ambiguous — clarify it first |
| ✓ | ratified | already signed off — shown only in the wide view (`a`) |
| ✗ | rejected | invalidated, kept for the record — shown only in the wide view (`a`) |
| ☠ | deleted | tombstoned, kept for history — shown only in the wide view (`a`) |

## How it works

`tl-ratify` is a thin, safe view over throughline's own Python API:

- **What needs ratifying** — every local item whose status is not the project's
  `ratified` role and is not a dead status. Ranking, colour and icon come from the
  concern each item earns.
- **Ratifying** mirrors `tl ratify`: it runs throughline's grounding gate
  over the composed union (refusing ambiguous or ungrounded items), sets the
  `ratified`-role status through the config-driven `set_status` choke point, records
  who signed off, and writes the item back to its own register.
- **Rejecting** calls throughline's `invalidate`, moving the item to the
  `invalidated` role and cascading `suspect` to its trusting dependents.

- **Reading an older graph** — a program that only reads graphs it has not
  migrated (the browser pages behind table.iddn.uk use this) can call
  `open_session(path, read_older=True)`. A graph at an older on-disk format is
  then read through throughline's tolerant reader and every write to it is refused
  with `ReadOnlySessionError`, naming `tl migrate`; a current graph opens as
  always. The cockpit itself still asks for an older graph to be migrated before
  it opens.

No status names are hardcoded: the project's `[status.roles]` and `[transitions]`
govern every move.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest -q
tl -C idd check --strict           # this repo is itself throughline-managed
tl -C idd docs --check             # its published spec must match that graph
```

This project practises what it automates: its own requirements live in
[`idd/`](https://github.com/rhodium-org/throughline-ratify/tree/main/idd) as a throughline graph, published as
[`idd/docs/spec.md`](https://github.com/rhodium-org/throughline-ratify/blob/main/idd/docs/spec.md), and CI gates every change on
`tl check --strict`.

The check composes a union because this graph adopts throughline's own graph as a
pinned source. A requirement here that tracks an upstream clause points
straight at it — `satisfies: tl:SR-0157` — so the citation is resolved
against a pinned edition of throughline's requirements rather than restated in a
rationale field that nothing validates.

## Licence

Created by Dr Henry J Grech-Cini ([ORCID 0009-0007-1565-7530](https://orcid.org/0009-0007-1565-7530)).
Copyright © 2026 Henry J Grech-Cini. Released under the Apache License 2.0 — see
[LICENSE](https://github.com/rhodium-org/throughline-ratify/blob/main/LICENSE) and [NOTICE](https://github.com/rhodium-org/throughline-ratify/blob/main/NOTICE).
