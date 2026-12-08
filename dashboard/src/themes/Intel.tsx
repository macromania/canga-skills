import { useView } from "../ctx";
import { figures } from "../components/figures";
import { Activity, Agents, Attention, Machine, Plan, PrTable, SpendPanel, Workers } from "../components/sections";
import { TopBar } from "../components/TopBar";
import { LinkGraph } from "../viz/LinkGraph";

const MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
/** A date-time group, the way a signal is stamped: day, hour and minute in UTC, month, year. */
export function dtg(iso: string | null | undefined): string {
  const t = iso ? new Date(iso) : null;
  if (!t || Number.isNaN(t.getTime())) return "–";
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(t.getUTCDate())}${p(t.getUTCHours())}${p(t.getUTCMinutes())}Z ${MONTHS[t.getUTCMonth()]} ${String(t.getUTCFullYear()).slice(2)}`;
}

function Marking() {
  return <p class="marking">Run data // Local only // Read-only</p>;
}

export function Intel() {
  const { snap, now, vocab, theme, setTheme } = useView();
  const { list, eta } = figures(snap, vocab, now);
  const p = snap.progress;
  return (
    <div class="intel-frame">
      <Marking />
      <TopBar theme={theme} onTheme={setTheme} />
      <main class="layout layout-intel">
        <section class="sitrep" aria-labelledby="sitrep-h">
          <div class="sitrep-brief">
            <div class="sitrep-head">
              <h2 id="sitrep-h">Situation report</h2>
              <p class="dtg">DTG {dtg(snap.generated_at)}</p>
            </div>
            <table class="brief-table">
              <caption class="visually-hidden">Progress</caption>
              <tbody>
                {list.map((f) => (
                  <tr key={f.key} class={f.tone ? `tone-${f.tone}` : ""}>
                    <th scope="row">
                      {f.label}
                      {f.label !== f.plain ? <span class="plain">{f.plain}</span> : null}
                    </th>
                    <td class="brief-value">
                      {f.compact}
                      {f.unit ? <span class="unit"> {f.unit}</span> : null}
                    </td>
                    <td class="brief-sub">{f.sub}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p class="assessment">
              <strong>Assessment.</strong>{" "}
              {p.eta.state === "done"
                ? "All objectives closed."
                : eta.confidence
                  ? `Completion projected ${eta.when}, ${eta.value} out. Confidence ${eta.confidence}: ${eta.basis}.`
                  : `No projection yet: ${eta.when}.`}
              {p.held ? ` ${p.held} objective${p.held === 1 ? "" : "s"} held for a person.` : ""}
            </p>
          </div>
          <div class="sitrep-graph">
            <h3>Link analysis</h3>
            <LinkGraph />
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
      <Marking />
    </div>
  );
}
