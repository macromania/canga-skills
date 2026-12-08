import { useView } from "../ctx";
import { idLabel, minutesSince, PHASE_LABEL, phaseIndex, span } from "../format";
import { figures } from "../components/figures";
import { Activity, Agents, Attention, Machine, Plan, PrTable, SpendPanel } from "../components/sections";
import { TopBar } from "../components/TopBar";
import { Badge, Empty, Meter, Panel, PhaseTrack, Ref } from "../components/ui";
import { IconCode, IconGear } from "../components/icons";
import { XPBar } from "../viz/XPBar";

const CLASS: Record<string, string> = { code: "Coder", ci: "Engineer" };

function Party() {
  const { snap, now, vocab } = useView();
  return (
    <Panel id="workers" title={vocab.sections.workers} aside={<span class="count">{snap.workers.length} / {snap.run.max_active} slots</span>}>
      {snap.workers.length === 0 ? (
        <Empty>The party is resting. Queued quests start as soon as a slot frees.</Empty>
      ) : (
        <ul class="party">
          {snap.workers.map((w) => {
            const energy = w.idle_minutes == null ? null : Math.max(0, 1 - w.idle_minutes / 45);
            return (
              <li key={String(w.n)} class="hero-card">
                <div class="hero-top">
                  <span class={`crest crest-${w.lane}`} aria-hidden="true">
                    {w.lane === "ci" ? <IconGear /> : <IconCode />}
                  </span>
                  <div>
                    <p class="hero-name">
                      <Ref n={w.n} /> {w.title ?? "Untitled"}
                    </p>
                    <p class="hero-class">
                      {CLASS[w.lane] ?? w.lane} · stage {phaseIndex(w.phase) + 1} of 5, {PHASE_LABEL[w.phase] ?? w.phase}
                    </p>
                  </div>
                </div>
                <PhaseTrack phase={w.phase} />
                <div class="hero-meter">
                  <span class="meter-label">Energy</span>
                  {energy == null ? (
                    <span class="meter-unknown">No reading yet</span>
                  ) : (
                    <Meter value={Math.round(energy * 100)} max={100} label="Energy: how recently the worker acted" tone={energy < 0.4 ? "warning" : undefined} />
                  )}
                  <span class="meter-note">{w.idle_minutes == null ? "" : w.idle_minutes < 1 ? "acting now" : `quiet ${span(w.idle_minutes)}`}</span>
                </div>
                <div class="flags">
                  {w.pr ? <Badge tone="info">PR {idLabel("pr", w.pr)}</Badge> : <Badge tone="neutral">no PR yet</Badge>}
                  {w.question ? <Badge tone="warning">question</Badge> : null}
                  {w.slow ? <Badge tone="warning">slowed</Badge> : null}
                  {w.restarts ? <Badge tone="critical">revived {w.restarts}×</Badge> : null}
                  <Badge tone="neutral">{span(minutesSince(w.spawned_at, now))} in</Badge>
                </div>
                {w.note ? <p class="hero-note">{w.note}</p> : null}
              </li>
            );
          })}
        </ul>
      )}
    </Panel>
  );
}

export function Gamified() {
  const { snap, now, vocab, theme, setTheme } = useView();
  const { list, eta } = figures(snap, vocab, now);
  const p = snap.progress;
  return (
    <>
      <TopBar theme={theme} onTheme={setTheme} />
      <main class="layout layout-gamified">
        <section class="window quest" aria-labelledby="quest-h">
          <div class="quest-head">
            <h2 id="quest-h">Quest: Epic {idLabel("item", snap.run.epic)}</h2>
            <p class="quest-goal">
              {p.eta.state === "done" ? "Quest complete. Every story is closed." : `Close ${p.remaining} more to finish ${snap.run.repo}.`}
            </p>
          </div>
          <div class="quest-level">
            <p class="level" aria-label={`Level ${p.done} of ${p.total}`}>
              <span class="lv">Lv</span>
              <span class="lv-num">{p.done}</span>
              <span class="lv-of">/ {p.total}</span>
            </p>
            <XPBar />
            <ul class="xp-legend" aria-label="Bar legend">
              <li><span class="key seg-done" aria-hidden="true" />Done</li>
              <li><span class="key seg-active" aria-hidden="true" />In play</li>
              {snap.progress.parked ? (
                <li><span class="key seg-parked" aria-hidden="true" />Parked</li>
              ) : null}
              <li><span class="key seg-queued" aria-hidden="true" />Waiting</li>
              <li><span class="key seg-triage" aria-hidden="true" />To triage</li>
              <li><span class="key seg-held" aria-hidden="true" />Held</li>
            </ul>
            <p class="quest-eta">
              {eta.confidence ? (
                <>
                  Quest complete in <strong>{eta.value}</strong>, around {eta.when}
                  {p.held ? `, leaving out ${p.held} held quest${p.held === 1 ? "" : "s"} that wait${p.held === 1 ? "s" : ""} for a person` : ""}.
                  {p.eta.hours && p.eta.left ? <> Next level in about {span((p.eta.hours / p.eta.left) * 60)}.</> : null}
                </>
              ) : (
                eta.when
              )}
            </p>
          </div>
          <ul class="stats">
            {list
              .filter((f) => f.key !== "total")
              .map((f) => (
                <li key={f.key} class={`stat ${f.tone ? `tone-${f.tone}` : ""}`}>
                  <span class="stat-label">{f.label}</span>
                  <span class="stat-value">
                    {f.compact}
                    {f.unit ? <span class="unit"> {f.unit}</span> : null}
                  </span>
                  <span class="stat-plain">
                    {f.plain} · {f.sub}
                  </span>
                </li>
              ))}
          </ul>
        </section>
        <Attention compact />
        <Party />
        <PrTable />
        <Plan />
        <div class="grid-2">
          <Agents />
          <SpendPanel />
        </div>
        <div class="grid-2">
          <Activity limit={20} />
          <Machine />
        </div>
      </main>
    </>
  );
}
