import { useView } from "../ctx";
import { countdown, pct } from "../format";
import { figures } from "../components/figures";
import { Activity, Agents, Attention, Machine, Plan, PrTable, SpendPanel, Workers } from "../components/sections";
import { TopBar } from "../components/TopBar";
import { CodeRain } from "../viz/CodeRain";

export const asciiBar = (part: number, whole: number, width = 30) => {
  const full = whole > 0 ? Math.round((part / whole) * width) : 0;
  return "█".repeat(full) + "░".repeat(Math.max(0, width - full));
};

export function Matrix() {
  const { snap, now, vocab, theme, setTheme } = useView();
  const { list, eta } = figures(snap, vocab, now);
  const p = snap.progress;
  return (
    <>
      <TopBar theme={theme} onTheme={setTheme} />
      <main class="layout layout-matrix">
        <section class="mx-lead" aria-labelledby="mx-h">
          <CodeRain />
          <div class="mx-readout">
            <h2 id="mx-h" class="mx-prompt">
              <span aria-hidden="true">$ </span>orch progress --epic {snap.run.epic}
            </h2>
            <p class="mx-bar" aria-label={`${p.done} of ${p.total} stories done`}>
              <span aria-hidden="true" class="bar-long">[{asciiBar(p.done, p.total)}]</span>
              <span aria-hidden="true" class="bar-short">[{asciiBar(p.done, p.total, 12)}]</span> {p.done}/{p.total} {pct(p.done, p.total)}%
            </p>
            <dl class="mx-figures">
              {list.map((f) => (
                <div key={f.key} class={`mx-figure ${f.tone ? `tone-${f.tone}` : ""}`}>
                  <dt>{f.label}</dt>
                  <dd>
                    {f.key === "eta" && eta.confidence ? `T-${countdown(p.eta.hours)}` : f.compact}
                    {f.unit ? <span class="mx-sub"> {f.unit}</span> : null}
                    <span class="mx-sub">{f.sub}</span>
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        </section>
        <Attention compact />
        <Workers />
        <PrTable />
        <div class="grid-2">
          <Agents />
          <SpendPanel />
        </div>
        <Plan />
        <div class="grid-2">
          <Activity limit={25} />
          <Machine />
        </div>
      </main>
    </>
  );
}
