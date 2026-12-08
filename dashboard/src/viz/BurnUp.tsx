import { useView } from "../ctx";
import { clock } from "../format";
import { useWidth } from "../components/ui";

/** Stories done against the run's scope over time, with the pace carried forward to the ETA. */
export function BurnUp({ height = 240, label = "Stories done over time, and the projected finish" }: { height?: number; label?: string }) {
  const { snap, now } = useView();
  const [ref, width] = useWidth<HTMLDivElement>();
  const pts = snap.history.map((h) => ({ t: Date.parse(h.at), total: h.total, done: h.done }));
  const eta = snap.progress.eta;
  const etaAt = eta.state === "estimate" && eta.at ? Date.parse(eta.at) : null;
  const target = snap.progress.done + (eta.left ?? 0);
  const pad = { l: 36, r: 16, t: 14, b: 26 };
  const w = Math.max(width, 240);
  const h = height;
  if (pts.length < 2) {
    return (
      <div ref={ref} class="chart chart-empty" style={{ height: `${h}px` }}>
        <p class="empty">The chart fills in as the loop records a point every few minutes.</p>
      </div>
    );
  }
  const t0 = pts[0].t;
  const t1 = Math.max(now, etaAt ?? now);
  const yMax = Math.max(...pts.map((p) => p.total), snap.progress.total, 1);
  const x = (t: number) => pad.l + ((t - t0) / Math.max(t1 - t0, 1)) * (w - pad.l - pad.r);
  const y = (v: number) => pad.t + (1 - v / yMax) * (h - pad.t - pad.b);
  const step = (key: "total" | "done") => {
    let d = `M${x(pts[0].t)},${y(pts[0][key])}`;
    for (let i = 1; i < pts.length; i++) d += `H${x(pts[i].t)}V${y(pts[i][key])}`;
    return d + `H${x(now)}`;
  };
  const lastDone = snap.progress.done;
  const ticks = [0, Math.round(yMax / 2), yMax];
  const hours = (t1 - t0) / 3600000;
  const every = hours > 72 ? 24 : hours > 24 ? 6 : hours > 8 ? 2 : 1;
  const xt: number[] = [];
  const first = new Date(t0);
  first.setMinutes(0, 0, 0);
  first.setHours(Math.ceil((first.getHours() + (t0 > first.getTime() ? 1 : 0)) / every) * every);
  for (let t = first.getTime(); t <= t1; t += every * 3600000) xt.push(t);
  const tickLabel = (t: number) => {
    const d = new Date(t);
    return d.getHours() === 0 ? d.toLocaleDateString("en-GB", { weekday: "short" }) : `${String(d.getHours()).padStart(2, "0")}:00`;
  };
  return (
    <div ref={ref} class="chart burnup">
      <svg width={w} height={h} role="img" aria-label={label}>
        <title>{label}</title>
        {ticks.map((v) => (
          <g key={v} class="grid">
            <line x1={pad.l} x2={w - pad.r} y1={y(v)} y2={y(v)} />
            <text x={pad.l - 8} y={y(v) + 4} text-anchor="end">
              {v}
            </text>
          </g>
        ))}
        {xt.map((t) => (
          <text key={t} class={`axis ${new Date(t).getHours() === 0 ? "is-day" : ""}`} x={x(t)} y={h - 6} text-anchor="middle">
            {tickLabel(t)}
          </text>
        ))}
        <path class="scope" d={step("total")} />
        <path class="done-area" d={`${step("done")}V${y(0)}H${x(t0)}Z`} />
        <path class="done" d={step("done")} />
        {etaAt ? <line class="projection" x1={x(now)} y1={y(lastDone)} x2={x(etaAt)} y2={y(target)} /> : null}
        <line class="now" x1={x(now)} x2={x(now)} y1={pad.t} y2={h - pad.b} />
        <circle class="now-dot" cx={x(now)} cy={y(lastDone)} r={4} />
        {etaAt ? (
          <g class="eta-mark">
            <circle cx={x(etaAt)} cy={y(target)} r={5} />
            <text x={x(etaAt) - 8} y={y(target) - 10} text-anchor="end">
              {clock(eta.at)}
            </text>
          </g>
        ) : null}
      </svg>
    </div>
  );
}
