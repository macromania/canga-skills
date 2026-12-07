# Multiplexers

Every worker, Reviewer, Merger, review job and the tick loop runs in a target
that a terminal multiplexer owns. `orch.py` opens it, types the launch command
into it, reads its screen to see whether the agent is at its prompt, and closes
it after the ticket merges. `scripts/mux.py` holds one adapter per multiplexer.
Paths are relative to the `cng-orchestrate` skill folder.

## The bundled adapters

| `multiplexer` | Runs on | A target is | Watch the run with |
|---|---|---|---|
| `cmux` | macOS | a cmux workspace, by UUID | the cmux sidebar |
| `tmux` | macOS, Linux, WSL | a window in the run's own session, `cng-<epic>`, by pane id (`%12`) | `tmux attach -t cng-<epic>` |
| `herdr` | macOS, Linux | a herdr workspace, by its root pane (`w3:p1`) | the herdr sidebar |
| `rex` | macOS, Linux | a tab in the run's own Rex session, `cng-<epic>`, by block id (`block:<uuid>`) | that session in Rex's session picker |

A config with no `multiplexer` uses cmux, as every run did before there was a
choice.

- **tmux** works detached, so in schedule mode the orchestrator itself needn't
  run inside tmux, and a run can live on a machine you reach over SSH. With
  `events: true` it must: the loop wakes the pane it was started from, on the
  run's own tmux server. It needs tmux 3.1 or later. `tmux_session` names the
  session (letters, digits, `-` and `_` only: tmux expands anything else), and
  `tmux_socket` runs it on a separate server (`tmux -L <socket>`), which the
  orchestrator then can't run inside.
  A tmux id is the pane and its server's pid, such as `%12@4242`. tmux numbers
  panes from `%0` again on every new server, so an id from before a restart
  reaches nothing instead of someone else's pane.
- **herdr** needs its server running: start `herdr`, or `herdr server` for a
  headless one. `herdr_session` names a session other than the default, for an
  orchestrator that runs outside herdr. Its sidebar shows each agent as
  working, idle or blocked.
- **Rex** needs its server running, which Rex for Mac starts; the adapter
  never starts one. Every worker, role, review job and the loop opens as a tab
  of one session, `cng-<epic>` (`rex_session` names another: letters, digits,
  `.`, `-` and `_`), which the first of them creates. Nothing takes focus.
  Rex's own Claude Code hook tells every new session to rename the session
  its pane is in after its task, which would scatter the run over a session
  per worker. So orchestrated Claude Code sessions are told to leave the name
  alone, the run folder remembers the session by id (`rex-session.json`), and
  each tab opened and each status shown gives the session its name back. The
  adapter lists every session, because a tab keeps its id when you move it to
  another one. With `events: true`, start the orchestrator directly in a Rex
  pane: inside a tmux, screen, zellij or herdr running in Rex, `$REX_BLOCK`
  names the pane hosting it, so the loop has no pane to wake; that pane is
  still never typed into or closed. Rex sometimes keeps the run's session
  after its last tab closes; the run's last step ends it with
  `orch.py mux cleanup`.

## Choose one in preflight

Preflight step 7 runs `orch.py mux detect`, which names the multiplexer to use
and why:

1. the one the orchestrator runs inside (`HERDR_ENV`, then `TMUX`, then
   `REX_BLOCK`, then `CMUX_WORKSPACE_ID`). Inside both herdr and tmux, it names
   neither, because it can't tell which is inside the other: ask the user. A
   tmux or herdr running in a Rex pane wins over Rex;
2. otherwise the first one installed: tmux, then herdr, then Rex, then cmux.

Choose it for a new run only. Changing `multiplexer` while workers run leaves
their workspaces unreachable; the tick reports each one with `ATTENTION`
instead of starting a second copy of its session.

Take that default unless the user named another. If none is found, stop and
report it as a missing prerequisite. Write it as `multiplexer` in the config,
then prove it with the live probe:

```bash
python3 scripts/orch.py --dir <run folder> mux check
```

The probe:

1. creates a scratch target in the run folder;
2. types a command whose output only a real shell can produce;
3. reads the output back;
4. presses Escape;
5. closes the target and checks that it is gone.

Each step prints `OK` or `FAILED`. A failure stops the run before any worker
starts. Record the choice with `orch.py decide`.

`orch.py mux list` lists the run's targets. `orch.py mux read <id> --lines 40`
prints a target's screen; `<id>` may also be the workspace `mux list` shows it in,
when that workspace holds one pane. `orch.py mux cleanup` ends the run's own tmux or Rex
session once nothing is left in it. Use these instead of a multiplexer's own commands,
so the same steps work everywhere.

## The contract

An adapter is a subclass of `Mux` in `scripts/mux.py` that implements nine
methods:

| Method | What it does |
|---|---|
| `available()` | `(ok, why)`: the binary is installed and its server answers |
| `self_id()` | the orchestrator's own target, from the environment its pane sets |
| `list()` | `{id: {"ref", "name"}}` for every live target; raises when the multiplexer can't be read, because `{}` means every worker is gone |
| `create(name, description, cwd)` | opens a target with a shell in `cwd`, without taking focus; returns `(ref, id)` |
| `close_target(id)` | closes it; returns `(ok, error)` |
| `paste(id, text)` | pastes the text as one paste, bracketed if it can, with no Enter |
| `press(id, key)` | presses `Enter` or `Escape` |
| `capture(id, lines)` | the last lines of the screen as plain text, or `None` when unreadable |
| `label(id, text)` | a short status on the target; may do nothing |

An adapter that must keep state between calls keeps it in `self.run_dir`, the
run folder (`None` for a probe outside a run), as the Rex adapter keeps the
run's session id.

The guards live in `Mux` itself, so an adapter can't skip them:

- It refuses an empty or malformed id. cmux once typed into the caller's own
  workspace when given an empty one.
- It refuses the orchestrator's own pane.
- It strips control characters, so a newline in an issue title can't press
  Enter early.
- It presses Enter exactly once.
- It won't close the orchestrator's own pane.

`orch.py` adds two more. Outside cmux, which refuses by itself, it reads the
screen before typing and won't type into a dialog that waits for a person
(Claude Code's bypass-mode warning, a folder-trust prompt). And it starts a
session by typing a short `sh <run folder>/launch/<name>.sh`, never the long
launch command, which a shell that hasn't drawn its prompt yet would cut at
1,024 bytes on macOS.

Names and descriptions come from issue titles, which other people write.
An adapter must keep them as plain text: tmux expands `#{...}` and runs
`#(...)` in window names and start folders, so the tmux adapter doubles every
`#`. Rex keeps them as they are, but its CLI would read a leading `-` as an
option, so the Rex adapter drops it.

An adapter that can paste and press Enter in one call overrides `submit`, as
the herdr adapter does with `pane run`. One whose paste types the bytes as they
are adds the bracketed-paste markers itself when the program turned that mode
on, as the Rex adapter does.

## When the user wants a multiplexer with no adapter

zellij, WezTerm, kitty and iTerm2 have no bundled adapter. If the user names one
of them:

1. **Copy the template.** Copy `assets/mux_template.py` into the run folder as
   `mux/<name>.py`. Fill in every method from that tool's own `--help` and
   documentation. Pass every value as its own argument; never build a shell
   string.
2. **Probe it.** Run
   `orch.py --dir <run folder> mux check --adapter mux/<name>.py` until every
   step prints `OK`. The probe prints the file's SHA-256.
3. **Ask the user.** Add it to the risk question in `references/preflight.md`
   step 10. It is code that types into the user's terminals, so the user
   approves it. Only after a yes, write `"multiplexer": "mux/<name>.py"` and
   `"multiplexer_sha256": "<digest>"` in the config.

`orch.py` loads an adapter file only from inside the run folder, and only while
its SHA-256 matches `multiplexer_sha256`. An adapter that changed after
approval fails every start with `MUX_NOT_APPROVED`; ask again. Never write an
adapter into the installed skill folder: `npx skills update` replaces it.

## Linux and WSL

`scripts/platform_probe.py` reads the machine:

- On macOS it uses `ps`, `lsof`, `sysctl` and `memory_pressure`.
- On Linux and WSL it uses `ps` and `/proc`, so `lsof` needn't be installed.

`orch.py machine` prints cores, memory, load, free memory, and free disk where
the worktrees go.

Worker briefs name the platform's lock command: `lockf -k -t <s> <file>` on
macOS, `flock -w <s> <file>` on Linux. A custom `heavy_slot_rule` in the config
must use the same command. The example config's rule is the macOS one.

On WSL, run everything on the Linux side:

- the multiplexer (tmux, or herdr);
- `claude` or `copilot`;
- `gh`;
- the repository, on the Linux filesystem (`~/src/...`), not under `/mnt/c`,
  where git and file watching are slow.

Windows Terminal only hosts the WSL shell. It can't read a pane's screen back,
so it can't be an adapter.
