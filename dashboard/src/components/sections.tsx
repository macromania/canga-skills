import { useState } from "preact/hooks";
import { useView } from "../ctx";
import {
  ago, clock, fmtInt, fmtUsd, idLabel, lineWords, minutesSince, pct, span, spendText, STAGE_LABEL, STAGE_ORDER, toneOf, verdictText,
} from "../format";
import type { Item, ItemStatus, Pr, PrStage } from "../types";
import { Badge, Empty, Meter, Panel, PhaseTrack, Ref, Tabs } from "./ui";

/* ---------- needs attention ---------- */

export function Attention({ compact = false }: { compact?: boolean }) {
  const { snap, now, vocab } = useView();
  const held = snap.items.filter((i) => i.status === "held");
  const lines = snap.attention;
  if (!lines.length && !held.length) {
    return compact ? null : (
      <Panel id="attention" title={vocab.sections.attention}>
        <Empty>Nothing is waiting on the orchestrator or on you.</Empty>
      </Panel>
    );
  }
  return (
    <Panel id="attention" title={vocab.sections.attention} aside={<span class="count">{lines.length + held.length}</span>}>
      <ul class="lines">
        {lines.map((l) => (
          <li key={l.text} class={`line tone-${toneOf(l.code)}`}>
            <Badge tone={toneOf(l.code)}>{l.code.replace(/_/g, " ").toLowerCase()}</Badge>
            <span class="line-text">{lineWords(l.text)}</span>
            <time class="line-at" dateTime={l.at ?? undefined}>{ago(l.at, now)}</time>
          </li>
        ))}
        {held.map((i) => (
          <li key={`held-${String(i.n)}`} class="line tone-warning">
            <Badge tone="warning">held</Badge>
            <span class="line-text">
              <Ref n={i.n} /> {i.title ?? ""}: {i.why ?? "needs a person"}
            </span>
            <span class="line-at">needs a person</span>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

/* ---------- workers ---------- */

export function Workers() {
  const { snap, now, vocab } = useView();
  const ws = snap.workers;
  return (
    <Panel id="workers" title={vocab.sections.workers} aside={<span class="count">{ws.length} of {snap.run.max_active}</span>}>
      {ws.length === 0 ? (
        <Empty>No worker is running. Queued stories start as slots free; held ones wait for a person.</Empty>
      ) : (
        <div class="table-wrap">
          <table class="table workers-table">
            <thead>
              <tr>
                <th scope="col">Story</th>
                <th scope="col">Phase</th>
                <th scope="col">PR</th>
                <th scope="col" class="num">Last activity</th>
              </tr>
            </thead>
            <tbody>
              {ws.map((w) => {
                const pr = snap.prs.find((p) => p.n === w.pr);
                const quiet = w.idle_minutes != null && w.idle_minutes > 20;
                return (
                  <tr key={String(w.n)}>
                    <td class="cell-story">
                      <div class="story-line">
                        <Ref n={w.n} />
                        <span class="story-title">{w.title ?? "Untitled"}</span>
                      </div>
                      {w.note ? <p class="story-note">{w.note}</p> : null}
                      <div class="flags">
                        <Badge tone="neutral">{w.lane}</Badge>
                        {w.question ? <Badge tone="warning">question waiting</Badge> : null}
                        {w.slow ? <Badge tone="warning">slow</Badge> : null}
                        {w.restarts ? <Badge tone="critical">restarted {w.restarts}×</Badge> : null}
                        {w.nudges ? <Badge tone="neutral">nudged {w.nudges}×</Badge> : null}
                      </div>
                    </td>
                    <td>
                      <PhaseTrack phase={w.phase} />
                      <div class="sub">for {span(minutesSince(w.phase_since, now))}</div>
                    </td>
                    <td>
                      {w.pr ? (
                        <>
                          <Ref kind="pr" n={w.pr} />
                          <div class="sub">{pr ? STAGE_LABEL[pr.stage] : "opened"}</div>
                        </>
                      ) : (
                        <span class="sub">not yet</span>
                      )}
                    </td>
                    <td class={`num ${quiet ? "is-quiet" : ""}`}>
                      {w.idle_minutes == null ? "–" : w.idle_minutes < 1 ? "now" : `${span(w.idle_minutes)} ago`}
                      <div class="sub">started {ago(w.spawned_at, now)}</div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}

/* ---------- pull requests ---------- */

const LANES: { key: string; label: string; stages: PrStage[] }[] = [
  { key: "person", label: "Waits on a person", stages: ["person"] },
  { key: "review", label: "Waiting for review", stages: ["review", "open"] },
  { key: "reviewing", label: "Reviewing", stages: ["reviewing"] },
  { key: "changes", label: "Changes asked", stages: ["changes", "failed"] },
  { key: "ci", label: "CI, verify, queue", stages: ["ci", "verifying", "queue"] },
  { key: "ready", label: "Ready", stages: ["ready"] },
  { key: "merged", label: "Merged", stages: ["merged"] },
];

export function pipelineLanes(prs: Pr[]) {
  // The person lane shows only when a PR waits there: it is the one lane that asks for someone.
  return LANES.map((l) => ({ ...l, prs: prs.filter((p) => l.stages.includes(p.stage)) })).filter(
    (l) => l.key !== "person" || l.prs.length,
  );
}

export function Pipeline({ showMerged = false }: { showMerged?: boolean }) {
  const { snap } = useView();
  const lanes = pipelineLanes(snap.prs);
  return (
    <ol class="pipeline" aria-label="Pull requests by stage">
      {lanes.map((l) => (
        <li key={l.key} class={`pipe-stage stage-${l.key} ${l.prs.length ? "" : "is-empty"}`}>
          <span class="pipe-count">{l.prs.length}</span>
          <span class="pipe-label">{l.label}</span>
          {l.key !== "merged" || showMerged ? (
            <span class="pipe-prs">
              {l.prs.slice(0, 6).map((p) => (
                <Ref key={p.n} kind="pr" n={p.n} />
              ))}
              {l.prs.length > 6 ? <span class="sub">+{l.prs.length - 6}</span> : null}
            </span>
          ) : null}
        </li>
      ))}
    </ol>
  );
}

export function PrTable() {
  const { snap, now, vocab } = useView();
  const [merged, setMerged] = useState(false);
  const order = (p: Pr) => STAGE_ORDER.indexOf(p.stage);
  const open = snap.prs.filter((p) => p.stage !== "merged" && p.stage !== "closed").sort((a, b) => order(a) - order(b));
  const done = snap.prs.filter((p) => p.stage === "merged" || p.stage === "closed").sort((a, b) => b.n - a.n);
  const rows = merged ? [...open, ...done] : open;
  return (
    <Panel
      id="prs"
      title={vocab.sections.prs}
      aside={
        <button type="button" class="link-button" aria-pressed={merged} onClick={() => setMerged(!merged)}>
          {merged ? "Hide finished" : `Show ${done.length} finished`}
        </button>
      }
    >
      <Pipeline />
      {rows.length === 0 ? (
        <Empty>No pull request is open. Workers open one when their change is ready for review.</Empty>
      ) : (
        <div class="table-wrap">
          <table class="table prs-table">
            <thead>
              <tr>
                <th scope="col">PR</th>
                <th scope="col">Story</th>
                <th scope="col">Stage</th>
                <th scope="col">Review</th>
                <th scope="col" class="num">Since</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((p) => (
                <tr key={p.n} class={`stage-row stage-${p.stage}`}>
                  <td>
                    <Ref kind="pr" n={p.n} />
                  </td>
                  <td>{p.item ? <Ref n={p.item} /> : <span class="sub">orchestrator</span>}</td>
                  <td>
                    <Badge tone={stageTone(p.stage)}>{STAGE_LABEL[p.stage]}</Badge>
                    {p.wait && p.stage !== "merged" ? <div class="sub">{p.wait}</div> : null}
                  </td>
                  <td>
                    {p.reviewer ? <span>{p.reviewer} at {p.head?.slice(0, 7)}</span> : null}
                    {p.verdict ? <span class={`verdict-${p.verdict}`}>{verdictText(p.verdict, p.blocking)}</span> : null}
                    {p.note ? <div class="sub">{p.note}</div> : null}
                    {!p.reviewer && !p.verdict ? <span class="sub">–</span> : null}
                  </td>
                  <td class="num">{p.since ? ago(p.since, now) : "–"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}

export const stageTone = (s: PrStage) =>
  s === "merged" || s === "ready"
    ? "positive"
    : s === "failed" || s === "closed"
      ? "critical"
      : s === "changes" || s === "person"
        ? "warning"
        : s === "review" || s === "open"
          ? "neutral"
          : "info";

/* ---------- plan ---------- */

type PlanFilter = "all" | "active" | "queued" | "done" | "held";
const FILTER_STATUSES: Record<PlanFilter, ItemStatus[]> = {
  all: ["active", "parked", "queued", "triage", "held", "done", "skipped"],
  active: ["active", "parked"],
  queued: ["queued", "triage"],
  done: ["done"],
  held: ["held"],
};
export const STATUS_LABEL: Record<ItemStatus, string> = {
  active: "Running", parked: "Parked", queued: "Queued", triage: "To triage", held: "Held", done: "Done", skipped: "Closed early",
};
export const statusTone = (s: ItemStatus) =>
  s === "done" ? "positive" : s === "active" || s === "parked" ? "info" : s === "held" || s === "triage" ? "warning" : "neutral";

export function waitsOn(item: Item, items: Item[]) {
  const done = new Set(items.filter((i) => i.status === "done" || i.status === "skipped").map((i) => i.n));
  return item.after.filter((a) => !done.has(a));
}

export function Plan() {
  const { snap, now, vocab } = useView();
  const [filter, setFilter] = useState<PlanFilter>("all");
  const count = (f: PlanFilter) => snap.items.filter((i) => FILTER_STATUSES[f].includes(i.status)).length;
  const rows = snap.items.filter((i) => FILTER_STATUSES[filter].includes(i.status));
  return (
    <Panel
      id="plan"
      title={vocab.sections.plan}
      aside={
        <span class="count">
          {snap.progress.total} stories{snap.progress.skipped ? `, and ${snap.progress.skipped} closed before a worker started` : ""}
        </span>
      }
    >
      <Tabs
        label="Show stories"
        value={filter}
        onChange={setFilter}
        options={[
          { key: "all", label: "All", count: count("all") },
          { key: "active", label: "In progress", count: count("active") },
          { key: "queued", label: "Queued", count: count("queued") },
          { key: "done", label: "Done", count: count("done") },
          { key: "held", label: "Held", count: count("held") },
        ]}
      />
      {rows.length === 0 ? (
        <Empty>No story is {filter === "held" ? "held" : filter === "active" ? "in progress" : filter}.</Empty>
      ) : (
        <div class="table-wrap">
          <table class="table plan-table">
            <thead>
              <tr>
                <th scope="col">Status</th>
                <th scope="col">Story</th>
                <th scope="col">Lane</th>
                <th scope="col">Waits on</th>
                <th scope="col">PR</th>
                <th scope="col" class="num">Time</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((i) => {
                const waits = waitsOn(i, snap.items);
                const took = i.closed_at && i.spawned_at ? (Date.parse(i.closed_at) - Date.parse(i.spawned_at)) / 60000 : null;
                return (
                  <tr key={String(i.n)} class={`status-row status-${i.status}`}>
                    <td>
                      <Badge tone={statusTone(i.status)}>{STATUS_LABEL[i.status]}</Badge>
                    </td>
                    <td class="cell-story">
                      <div class="story-line">
                        <Ref n={i.n} />
                        <span class="story-title">{i.title ?? "Untitled"}</span>
                      </div>
                      {i.why && i.status !== "done" ? <p class="story-note">{i.why}</p> : null}
                    </td>
                    <td>
                      {i.lane ?? "–"}
                      {i.light_plan ? <div class="sub">light plan</div> : null}
                    </td>
                    <td>
                      {waits.length ? waits.map((a) => <Ref key={String(a)} n={a} />) : <span class="sub">–</span>}
                      {waits.length && i.early_start ? <div class="sub">starts early</div> : null}
                    </td>
                    <td>{i.pr ? <Ref kind="pr" n={i.pr} /> : <span class="sub">–</span>}</td>
                    <td class="num">
                      {took != null ? `took ${span(took)}` : i.spawned_at ? `${span(minutesSince(i.spawned_at, now))} in` : "–"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}

/* ---------- agents ---------- */

export function Agents() {
  const { snap, now, vocab } = useView();
  return (
    <Panel id="agents" title={vocab.sections.agents}>
      <ul class="agents">
        {snap.agents.map((a) => {
          const busy = Boolean(a.job) || Boolean(a.ci?.length || a.verify?.length || a.queue?.length);
          return (
            <li key={a.role} class={`agent ${busy ? "is-busy" : "is-idle"} role-${a.role}`}>
              <span class="agent-dot" aria-hidden="true" />
              <div class="agent-main">
                <strong class="agent-name">{a.label}</strong>
                <span class="agent-mode">
                  {a.mode === "jobs" ? "fresh session per review" : a.mode === "script" ? "scripted in the loop" : a.mode === "events" ? "woken by the loop" : a.mode}
                </span>
              </div>
              <div class="agent-work">
                {a.job ? (
                  <span>
                    Reviewing <Ref kind="pr" n={a.job.pr} /> at {a.job.head.slice(0, 7)}, {ago(a.job.started_at, now).replace(" ago", "")}
                  </span>
                ) : a.ci?.length || a.verify?.length || a.queue?.length ? (
                  <span>
                    {a.ci?.length ? <>CI on {a.ci.map((p) => <Ref key={p} kind="pr" n={p} />)}</> : null}
                    {a.verify?.length ? <> verifying {a.verify.map((p) => <Ref key={p} kind="pr" n={p} />)}</> : null}
                    {a.queue?.length ? <> merge queue: {a.queue.map((p) => <Ref key={p} kind="pr" n={p} />)}</> : null}
                  </span>
                ) : (
                  <span class="sub">{a.role === "orchestrator" ? (a.workspace ?? "–") : "idle"}</span>
                )}
                {a.jobs_run != null ? <div class="sub">{a.jobs_run} jobs run</div> : null}
              </div>
            </li>
          );
        })}
      </ul>
    </Panel>
  );
}

/* ---------- spend ---------- */

export function SpendPanel() {
  const { snap, vocab } = useView();
  const s = snap.spend;
  const t = spendText(s);
  const unitOf = (m: { credits: number; tokens: number }) => (s.unit === "tokens" ? m.tokens : m.credits);
  const top = Math.max(1, ...s.by_model.map(unitOf));
  const all = s.by_model.reduce((a, m) => a + unitOf(m), 0);
  return (
    <Panel id="spend" title={vocab.sections.spend} aside={<span class="count">{t.usd}</span>}>
      <p class="spend-total">
        <strong>{t.value}</strong> <span class="sub">{t.detail}</span>
      </p>
      {s.budget && s.unit === "credits" && s.credits != null ? (
        <Meter value={s.credits} max={s.budget} label="Credits used of the budget" tone={s.credits >= 0.9 * s.budget ? "warning" : undefined} />
      ) : null}
      {s.by_model.length ? (
        <table class="table spend-table">
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col" class="num">{s.unit === "tokens" ? "Tokens" : "Credits"}</th>
              <th scope="col" class="num">Share</th>
            </tr>
          </thead>
          <tbody>
            {s.by_model.map((m) => (
              <tr key={m.model}>
                <td>
                  <span class="model">{m.model}</span>
                  <div class="bar" style={{ width: `${(unitOf(m) / top) * 100}%` }} aria-hidden="true" />
                </td>
                <td class="num">{s.unit === "tokens" ? `${(m.tokens / 1e6).toFixed(1)}M` : fmtInt(m.credits)}</td>
                <td class="num">{pct(unitOf(m), all)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <Empty>The first full tick reads the spend.</Empty>
      )}
    </Panel>
  );
}

/* ---------- activity ---------- */

export function Activity({ limit = 30 }: { limit?: number }) {
  const { snap, vocab } = useView();
  const [more, setMore] = useState(false);
  const rows = more ? snap.activity : snap.activity.slice(0, limit);
  return (
    <Panel id="activity" title={vocab.sections.activity}>
      {rows.length === 0 ? (
        <Empty>Each round's lines appear here once the loop has run.</Empty>
      ) : (
        <ol class="feed">
          {rows.map((l, i) => (
            <li key={`${l.at}-${i}`} class={`feed-row tone-${toneOf(l.code)}`}>
              <time dateTime={l.at ?? undefined}>{clock(l.at, false)}</time>
              <span class="feed-code">{l.code.replace(/_/g, " ").toLowerCase()}</span>
              <span class="feed-text">{lineWords(l.text)}</span>
            </li>
          ))}
        </ol>
      )}
      {snap.activity.length > limit ? (
        <button type="button" class="link-button" onClick={() => setMore(!more)}>
          {more ? "Show fewer" : `Show all ${snap.activity.length}`}
        </button>
      ) : null}
    </Panel>
  );
}

/* ---------- machine and loop ---------- */

export function Machine() {
  const { snap, now, vocab } = useView();
  const m = snap.machine;
  const rows: [string, string][] = [
    ["Loop", snap.loop.events ? (snap.loop.running ? `running since ${ago(snap.loop.running_since, now)}` : "stopped") : "scheduled ticks"],
    ["Last full tick", ago(snap.loop.last_tick, now)],
    ["Load, 15 min", m.load15 == null ? "–" : m.load15.toFixed(1)],
    ["Free memory", m.free_pct == null ? "–" : `${m.free_pct}%`],
    ["Free disk", m.disk_gb == null ? "–" : `${fmtInt(m.disk_gb)} GB`],
    ["Actions this month", m.actions ? `${fmtUsd(m.actions.spent)}${m.actions.budget ? ` of ${fmtUsd(m.actions.budget)}` : ""}` : "not read"],
    ["Decisions", snap.run.decisions.where === "file" ? `${snap.run.decisions.count ?? 0} in the log` : snap.run.decisions.indexes.map((i) => idLabel("item", i)).join(", ") || "none"],
    ["Human checklist", snap.run.human_checklist ? idLabel("item", snap.run.human_checklist) : "none yet"],
    ["Run started", snap.run.started_at ? `${clock(snap.run.started_at)} (${ago(snap.run.started_at, now)})` : "–"],
  ];
  return (
    <Panel id="machine" title={vocab.sections.machine}>
      <dl class="facts">
        {rows.map(([k, v]) => (
          <div key={k} class="fact">
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
    </Panel>
  );
}
