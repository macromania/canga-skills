# Run dashboard for cng-orchestrate

The page `cng-orchestrate` serves on 127.0.0.1 while a run goes, from the loop or
on demand (`orch.py dashboard serve`). It shows
the run folder's `dashboard/snapshot.json` in five dashboard types: executive,
gamified, SaaS admin, matrix and intelligence. See
`skills/cng-orchestrate/references/mechanics.md`, "The progress table and the
dashboard".

Installs never build it. The built page is committed in
`skills/cng-orchestrate/assets/dashboard/`, so the skill needs no Node.

## Build

```bash
make dashboard          # npm ci, typecheck, and build into the skill's assets/
```

Commit the rebuilt assets with the source; CI rebuilds and fails on a difference.

## Work on it

```bash
cd dashboard
npm ci
ORCH_SNAPSHOT=<run folder>/dashboard/snapshot.json npm run dev
```

`orch.py --dir <run folder> progress` writes nothing; a tick, a loop round or
`orch.py dashboard serve` writes the snapshot. For a run to look at,
`python3 dashboard/demo/make_demo.py <folder>` writes a synthetic one and its
snapshot; add `--jira` for a Jira and Bitbucket run.

## Screenshots

The skill's README shows `screenshots/<type>.png`, one per dashboard type. To
take them again after the page changes:

```bash
sleep 3600 &                                     # stands in for the loop, so it shows as live
python3 dashboard/demo/make_demo.py <folder>/synthetic-demo --loop-pid $!
python3 skills/cng-orchestrate/scripts/orch.py --dir <folder>/synthetic-demo dashboard serve
```

Open the address it prints with `#theme=<type>` at a 1440×900 window, and save
the first screen as `screenshots/<type>.png` (`executive`, `saas`, `gamified`,
`matrix`, `intel`). Look at each one before you commit it: the leak scan can't
read images.

## Layout

| Path | What it is |
|---|---|
| `src/types.ts` | The snapshot's shape; `build_snapshot` in `orch.py` writes it |
| `src/components/` | The top bar, the seven figures, and the sections every type shares |
| `src/themes/` | One file per dashboard type: what leads, and in what order |
| `src/viz/` | The burn-up chart, the XP bar, the code rain and the link chart |
| `src/styles/` | `base.css`, then one file per type |
| `demo/make_demo.py` | A synthetic run folder for development and the screenshots |
| `screenshots/` | The README's screenshots, one per type |
