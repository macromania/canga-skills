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
`orch.py dashboard serve` writes the snapshot.

## Layout

| Path | What it is |
|---|---|
| `src/types.ts` | The snapshot's shape; `build_snapshot` in `orch.py` writes it |
| `src/components/` | The top bar, the seven figures, and the sections every type shares |
| `src/themes/` | One file per dashboard type: what leads, and in what order |
| `src/viz/` | The burn-up chart, the XP bar, the code rain and the link chart |
| `src/styles/` | `base.css`, then one file per type |
