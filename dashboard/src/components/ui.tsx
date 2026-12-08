import type { ComponentChildren, RefObject } from "preact";
import { useEffect, useRef, useState } from "preact/hooks";
import { useId } from "../ctx";
import type { IdKind } from "../format";
import type { ItemId } from "../types";
import { PHASES, PHASE_LABEL, phaseIndex } from "../format";

export function Panel(props: { id: string; title: string; aside?: ComponentChildren; children: ComponentChildren; class?: string }) {
  return (
    <section class={`panel panel-${props.id} ${props.class ?? ""}`} aria-labelledby={`h-${props.id}`} id={props.id}>
      <header class="panel-head">
        <h2 id={`h-${props.id}`}>{props.title}</h2>
        {props.aside ? <div class="panel-aside">{props.aside}</div> : null}
      </header>
      <div class="panel-body">{props.children}</div>
    </section>
  );
}

/** An item or a PR: its label, linked to the tracker or forge when the run gives an address for it. */
export function Ref({ kind = "item", n }: { kind?: IdKind; n: ItemId | null | undefined }) {
  const id = useId();
  if (n == null) return <span class="ref ref-none">–</span>;
  const url = id.url(kind, n);
  if (!url) return <span class="ref">{id.label(kind, n)}</span>;
  return (
    <a class="ref" href={url} target="_blank" rel="noreferrer noopener">
      {id.label(kind, n)}
    </a>
  );
}

export function Badge({ tone, children, title }: { tone: string; children: ComponentChildren; title?: string }) {
  return (
    <span class={`badge tone-${tone}`} title={title}>
      {children}
    </span>
  );
}

export function Meter({ value, max, label, tone }: { value: number; max: number; label: string; tone?: string }) {
  const p = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
  return (
    <div class={`meter ${tone ? `tone-${tone}` : ""}`} role="meter" aria-valuemin={0} aria-valuemax={max} aria-valuenow={value} aria-label={label}>
      <div class="meter-fill" style={{ width: `${p}%` }} />
    </div>
  );
}

/** The five phases a worker passes through, with the current one marked. */
export function PhaseTrack({ phase }: { phase: string }) {
  const at = phaseIndex(phase);
  const known = (PHASES as readonly string[]).includes(phase);
  return (
    <span class="phase-track" aria-label={`Phase: ${PHASE_LABEL[phase] ?? phase}`}>
      <span class="phase-steps" aria-hidden="true">
        {PHASES.map((p, i) => (
          <span key={p} class={`phase-step ${known && i < at ? "is-past" : ""} ${known && i === at ? "is-now" : ""}`} />
        ))}
      </span>
      <span class="phase-label">{PHASE_LABEL[phase] ?? phase}</span>
    </span>
  );
}

export function Empty({ children }: { children: ComponentChildren }) {
  return <p class="empty">{children}</p>;
}

/** The element's width, kept current, for charts drawn at their real size. */
export function useWidth<T extends HTMLElement>(): [RefObject<T | null>, number] {
  const ref = useRef<T>(null);
  const [w, setW] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setW(Math.round(e.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, w];
}

export function Tabs<K extends string>(props: { label: string; value: K; options: { key: K; label: string; count?: number }[]; onChange: (k: K) => void }) {
  const onKey = (e: KeyboardEvent) => {
    const i = props.options.findIndex((o) => o.key === props.value);
    const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    e.preventDefault();
    const next = props.options[(i + step + props.options.length) % props.options.length];
    props.onChange(next.key);
    ((e.currentTarget as HTMLElement).querySelector(`[data-key="${next.key}"]`) as HTMLElement | null)?.focus();
  };
  return (
    <div class="tabs" role="tablist" aria-label={props.label} onKeyDown={onKey}>
      {props.options.map((o) => (
        <button
          key={o.key}
          type="button"
          role="tab"
          data-key={o.key}
          aria-selected={o.key === props.value}
          tabIndex={o.key === props.value ? 0 : -1}
          class="tab"
          onClick={() => props.onChange(o.key)}
        >
          {o.label}
          {o.count != null ? <span class="tab-count">{o.count}</span> : null}
        </button>
      ))}
    </div>
  );
}
