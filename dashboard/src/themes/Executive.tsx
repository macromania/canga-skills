import { useView } from "../ctx";
import { ago, pct } from "../format";
import { figures, type Figure } from "../components/figures";
import { Activity, Agents, Attention, Machine, Plan, PrTable, SpendPanel, Workers } from "../components/sections";
import { TopBar } from "../components/TopBar";
import { BurnUp } from "../viz/BurnUp";

export function FigureTable({ list, caption }: { list: Figure[]; caption: string }) {
  return (
    <table class="figure-table">
      <caption>{caption}</caption>
      <tbody>
        {list.map((f) => (
          <tr key={f.key} class={f.tone ? `tone-${f.tone}` : ""}>
            <th scope="row">
              <span class="figure-label">{f.label}</span>
              <span class="figure-sub">{f.sub}</span>
            </th>
            <td class="figure-value">{f.value}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function Executive() {
  const { snap, now, vocab, theme, setTheme } = useView();
  const { list, eta } = figures(snap, vocab, now);
  const p = snap.progress;
  return (
    <>
      <TopBar theme={theme} onTheme={setTheme} />
      <main class="layout layout-executive">
        <section class="exec-lead" aria-labelledby="exec-verdict">
          <div class="exec-story">
            <h2 id="exec-verdict" class="verdict">
              {p.eta.state === "done" ? (
                <>Every story is closed.</>
              ) : (
                <>
                  <span class="verdict-num">{p.remaining}</span> of {p.total} stories left.{" "}
                  {eta.confidence ? (
                    <>
                      Finishing around <span class="verdict-when">{eta.when}</span>.
                    </>
                  ) : (
                    <>Finish time: {eta.when}.</>
                  )}
                </>
              )}
            </h2>
            <p class="verdict-sub">
              <span class="verdict-pace">
                {pct(p.done, p.total)}% done since the run started {ago(snap.run.started_at, now)}.
                {eta.basis ? ` Pace: ${eta.basis}.` : ""}
                {eta.confidence ? ` Confidence ${eta.confidence}.` : ""}
              </span>
              {eta.confidence && p.held
                ? ` The finish time leaves out ${p.held === 1 ? "1 held story, which waits" : `${p.held} held stories, which wait`} for a person.`
                : ""}
            </p>
          </div>
          <FigureTable list={list} caption="Progress" />
          <div class="exec-chart">
            <BurnUp height={250} />
          </div>
        </section>
        <Attention compact />
        <div class="grid-2">
          <Workers />
          <Agents />
        </div>
        <PrTable />
        <div class="grid-2">
          <SpendPanel />
          <Machine />
        </div>
        <Plan />
        <Activity limit={15} />
      </main>
    </>
  );
}
