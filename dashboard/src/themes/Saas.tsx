import { useView } from "../ctx";
import { idLabel } from "../format";
import { figures } from "../components/figures";
import { Activity, Agents, Attention, Machine, Pipeline, Plan, PrTable, SpendPanel, Workers } from "../components/sections";
import { LoopStatus, ThemeSwitch } from "../components/TopBar";
import { Panel } from "../components/ui";
import { BurnUp } from "../viz/BurnUp";

const NAV: [string, string][] = [
  ["overview", "Overview"],
  ["workers", "Workers"],
  ["prs", "Pull requests"],
  ["plan", "Plan"],
  ["agents", "Agents"],
  ["spend", "Spend"],
  ["activity", "Activity"],
  ["machine", "System"],
];

export function Saas() {
  const { snap, now, vocab, theme, setTheme } = useView();
  const { list } = figures(snap, vocab, now);
  return (
    <div class="saas-shell">
      <nav class="rail" aria-label="Sections">
        <p class="rail-brand">
          <span class="brand-mark" aria-hidden="true" />
          Orchestrate
        </p>
        <ul>
          {NAV.map(([id, label]) => (
            <li key={id}>
              <a href={`#${id}`} onClick={(e) => {
                e.preventDefault();
                document.getElementById(id)?.scrollIntoView({ block: "start" });
              }}>
                {label}
              </a>
            </li>
          ))}
        </ul>
        <p class="rail-foot">
          {snap.run.harness_label} · {snap.run.multiplexer}
        </p>
      </nav>
      <div class="saas-main">
        <header class="topbar saas-top">
          <nav class="crumbs" aria-label="Breadcrumb">
            <ol>
              <li>Runs</li>
              <li aria-current="page">{snap.run.name}</li>
            </ol>
          </nav>
          <LoopStatus />
          <ThemeSwitch value={theme} onChange={setTheme} />
        </header>
        <main class="layout layout-saas">
          <div class="page-head" id="overview">
            <h1>
              Epic {idLabel("item", snap.run.epic)} <span class="page-repo">{snap.run.repo}</span>
            </h1>
            <p class="sub">
              {snap.run.max_active} worker slots · {snap.run.model} · merges {snap.run.merge ? "scripted" : "by the Merger"}
            </p>
          </div>
          <ul class="kpis" aria-label="Progress">
            {list.map((f) => (
              <li key={f.key} class={`kpi ${f.tone ? `tone-${f.tone}` : ""}`}>
                <span class="kpi-label">{f.label}</span>
                <span class="kpi-value">
                  {f.compact}
                  {f.unit ? <span class="unit"> {f.unit}</span> : null}
                </span>
                <span class="kpi-sub">{f.sub}</span>
              </li>
            ))}
          </ul>
          <div class="grid-2 grid-wide-left">
            <Panel id="burnup" title="Stories done">
              <BurnUp height={220} />
            </Panel>
            <Panel id="pipeline" title="Pipeline">
              <Pipeline showMerged />
            </Panel>
          </div>
          <Attention compact />
          <Workers />
          <PrTable />
          <Plan />
          <div class="grid-2">
            <Agents />
            <SpendPanel />
          </div>
          <div class="grid-2">
            <Activity />
            <Machine />
          </div>
        </main>
      </div>
    </div>
  );
}
