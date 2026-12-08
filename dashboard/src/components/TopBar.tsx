import { useView } from "../ctx";
import { ago, HEALTH_TEXT, idLabel, nextTick } from "../format";
import { THEMES, type Theme } from "../types";
import { VOCAB } from "../vocab";

export function ThemeSwitch({ value, onChange }: { value: Theme; onChange: (t: Theme) => void }) {
  return (
    <>
      <label class="theme-select">
        <span>Dashboard type</span>
        <select value={value} onChange={(e) => onChange((e.currentTarget as HTMLSelectElement).value as Theme)}>
          {THEMES.map((t) => (
            <option key={t} value={t}>
              {VOCAB[t].name}
            </option>
          ))}
        </select>
      </label>
      <ThemeRadios value={value} onChange={onChange} />
    </>
  );
}

function ThemeRadios({ value, onChange }: { value: Theme; onChange: (t: Theme) => void }) {
  return (
    <fieldset class="theme-switch">
      <legend class="visually-hidden">Dashboard type</legend>
      {THEMES.map((t, i) => (
        <label key={t} class={`theme-option ${t === value ? "is-on" : ""}`} title={`${VOCAB[t].blurb} (press ${i + 1})`}>
          <input type="radio" name="theme" value={t} checked={t === value} onChange={() => onChange(t)} />
          <span>{VOCAB[t].name}</span>
        </label>
      ))}
    </fieldset>
  );
}

export function LoopStatus() {
  const { snap, now, health } = useView();
  const detail =
    health === "offline"
      ? "showing the last snapshot"
      : health === "stopped"
        ? `last round ${ago(snap.loop.last_round, now)} · no next tick until it starts again`
        : snap.loop.events
          ? `round ${ago(snap.loop.last_round, now)} · next tick ${nextTick(snap, now)}`
          : `tick ${ago(snap.loop.last_tick, now)}`;
  return (
    <p class={`loop-status health-${health}`} role="status">
      <span class="pulse" aria-hidden="true" />
      <strong>{HEALTH_TEXT[health]}</strong>
      <span class="loop-detail">{detail}</span>
    </p>
  );
}

export function TopBar({ theme, onTheme }: { theme: Theme; onTheme: (t: Theme) => void }) {
  const { snap } = useView();
  return (
    <header class="topbar">
      <div class="run-id">
        <h1>
          <span class="run-epic">Epic {idLabel("item", snap.run.epic)}</span>
          <span class="run-repo">{snap.run.repo}</span>
        </h1>
        <p class="run-meta">
          {snap.run.name} · {snap.run.harness_label} on {snap.run.multiplexer} · {snap.run.model}
        </p>
      </div>
      <LoopStatus />
      <ThemeSwitch value={theme} onChange={onTheme} />
    </header>
  );
}
