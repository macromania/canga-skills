import { useView } from "../ctx";
import type { Item, ItemId } from "../types";
import { idLabel } from "../format";
import { useWidth } from "../components/ui";
import { STATUS_LABEL } from "../components/sections";

/** A link chart of the run: the epic at the centre, its parents around it, every story on the outer ring with its
 * PR beside it, and an arc for each story that waits on another. */
export function LinkGraph({ height = 420 }: { height?: number }) {
  const { snap } = useView();
  const [ref, width] = useWidth<HTMLDivElement>();
  const w = Math.max(width, 280);
  const h = Math.min(height, Math.max(w * 0.9, 300));
  const cx = w / 2;
  const cy = h / 2;
  const R = Math.min(w, h) / 2 - 34;
  const items = snap.items.filter((i) => i.status !== "skipped");
  const parents = [...new Set(items.map((i) => i.parent ?? snap.run.epic))];
  const byParent = parents.map((p) => items.filter((i) => (i.parent ?? snap.run.epic) === p));
  const gap = 0.12;
  const span = Math.PI * 2 - gap * parents.length;
  const pos = new Map<ItemId, { x: number; y: number; a: number; it: Item }>();
  const pPos = new Map<ItemId, { x: number; y: number }>();
  let a0 = -Math.PI / 2;
  byParent.forEach((group, gi) => {
    const share = (group.length / Math.max(items.length, 1)) * span;
    const mid = a0 + share / 2;
    pPos.set(parents[gi], { x: cx + Math.cos(mid) * R * 0.34, y: cy + Math.sin(mid) * R * 0.34 });
    group.forEach((it, i) => {
      const a = a0 + (share * (i + 0.5)) / group.length;
      pos.set(it.n, { x: cx + Math.cos(a) * R * 0.8, y: cy + Math.sin(a) * R * 0.8, a, it });
    });
    a0 += share + gap;
  });
  const deps: [ItemId, ItemId][] = [];
  for (const it of items) for (const d of it.after) if (pos.has(d)) deps.push([d, it.n]);
  const label = `Link chart: ${items.length} stories under ${parents.length} parents, ${deps.length} dependencies`;
  return (
    <div ref={ref} class="chart linkgraph">
      <svg width={w} height={h} role="img" aria-label={label}>
        <title>{label}</title>
        <circle class="ring" cx={cx} cy={cy} r={R * 0.8} />
        <circle class="ring ring-inner" cx={cx} cy={cy} r={R * 0.34} />
        {parents.map((p) => {
          const pp = pPos.get(p)!;
          return <line key={`pe-${String(p)}`} class="edge edge-parent" x1={cx} y1={cy} x2={pp.x} y2={pp.y} />;
        })}
        {items.map((it) => {
          const q = pos.get(it.n)!;
          const pp = pPos.get(it.parent ?? snap.run.epic)!;
          return <line key={`ip-${String(it.n)}`} class={`edge edge-item status-${it.status}`} x1={pp.x} y1={pp.y} x2={q.x} y2={q.y} />;
        })}
        {deps.map(([from, to]) => {
          const a = pos.get(from)!;
          const b = pos.get(to)!;
          const mx = cx + ((a.x + b.x) / 2 - cx) * 0.3;
          const my = cy + ((a.y + b.y) / 2 - cy) * 0.3;
          return <path key={`d-${String(from)}-${String(to)}`} class="edge edge-dep" d={`M${a.x},${a.y}Q${mx},${my} ${b.x},${b.y}`} />;
        })}
        {items.map((it) => {
          const q = pos.get(it.n)!;
          if (!it.pr) return null;
          const px = cx + Math.cos(q.a) * (R * 0.8 + 17);
          const py = cy + Math.sin(q.a) * (R * 0.8 + 17);
          const pr = snap.prs.find((p) => p.n === it.pr);
          return (
            <g key={`pr-${String(it.n)}`}>
              <line class="edge edge-pr" x1={q.x} y1={q.y} x2={px} y2={py} />
              <rect class={`pr-node stage-${pr?.stage ?? "open"}`} x={px - 4} y={py - 4} width={8} height={8}>
                <title>PR {idLabel("pr", it.pr)}</title>
              </rect>
            </g>
          );
        })}
        <circle class="node node-epic" cx={cx} cy={cy} r={11}>
          <title>Epic {idLabel("item", snap.run.epic)}</title>
        </circle>
        <text class="node-label label-epic" x={cx} y={cy + 4} text-anchor="middle">
          {typeof snap.run.epic === "number" ? snap.run.epic : ""}
        </text>
        {parents.map((p) => {
          const pp = pPos.get(p)!;
          return (
            <g key={`p-${String(p)}`}>
              <circle class="node node-parent" cx={pp.x} cy={pp.y} r={7}>
                <title>Parent {idLabel("item", p)}</title>
              </circle>
              <text class="node-label" x={pp.x} y={pp.y - 11} text-anchor="middle">
                {idLabel("item", p)}
              </text>
            </g>
          );
        })}
        {items.map((it) => {
          const q = pos.get(it.n)!;
          const loud = it.status === "active" || it.status === "parked" || it.status === "held" || it.status === "triage";
          const lx = cx + Math.cos(q.a) * (R * 0.8 + 32);
          const ly = cy + Math.sin(q.a) * (R * 0.8 + 32) + 4;
          return (
            <g key={`n-${String(it.n)}`}>
              {it.status === "active" ? <circle class="node-halo" cx={q.x} cy={q.y} r={10} /> : null}
              <circle class={`node node-item status-${it.status}`} cx={q.x} cy={q.y} r={loud ? 6 : 4.5}>
                <title>
                  {idLabel("item", it.n)} {it.title ?? ""} ({STATUS_LABEL[it.status]})
                </title>
              </circle>
              {loud ? (
                <text class={`node-label status-${it.status}`} x={lx} y={ly} text-anchor={Math.cos(q.a) < -0.2 ? "end" : Math.cos(q.a) > 0.2 ? "start" : "middle"}>
                  {idLabel("item", it.n).replace(/^#/, "")}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
      <ul class="legend" aria-label="Legend">
        {(["active", "parked", "queued", "done", "held", "triage"] as const).map((s) => (
          <li key={s}>
            <span class={`key status-${s}`} aria-hidden="true" />
            {STATUS_LABEL[s]}
          </li>
        ))}
        <li>
          <span class="key key-pr" aria-hidden="true" />
          PR
        </li>
        <li>
          <span class="key key-dep" aria-hidden="true" />
          Waits on
        </li>
      </ul>
    </div>
  );
}
