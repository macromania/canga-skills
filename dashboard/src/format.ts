import type { Eta, ItemId, PrStage, Snapshot, Spend } from "./types";

export type IdKind = "item" | "pr";

/** How the page names an item or a PR: a Jira key as it is, a number as `#n`. */
export const idLabel = (_kind: IdKind, id: ItemId) => (typeof id === "string" ? id : `#${id}`);

/** Where an item or a PR links, from the run's templates; only an `https://` address counts. */
export function idUrl(kind: IdKind, id: ItemId, links: Snapshot["run"]["links"]): string | null {
  const template = links?.[kind];
  if (!template) return null;
  const url = template.replace("{id}", encodeURIComponent(String(id)));
  return url.startsWith("https://") ? url : null;
}

const int = new Intl.NumberFormat("en", { maximumFractionDigits: 0 });
const usd = new Intl.NumberFormat("en", { style: "currency", currency: "USD", maximumFractionDigits: 2 });

export const fmtInt = (n: number | null | undefined) => (n == null ? "–" : int.format(n));
export const fmtUsd = (n: number | null | undefined) => (n == null ? "–" : usd.format(n));
export const pct = (part: number, whole: number) => (whole > 0 ? Math.round((part / whole) * 100) : 0);

export const ms = (iso: string | null | undefined) => (iso ? Date.parse(iso) : NaN);

export function ago(iso: string | null | undefined, now: number): string {
  const t = ms(iso);
  if (Number.isNaN(t)) return "never";
  const s = Math.max(0, Math.round((now - t) / 1000));
  if (s < 60) return `${s} s ago`;
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${(s / 3600).toFixed(s < 36000 ? 1 : 0)} h ago`;
  return `${Math.round(s / 86400)} d ago`;
}

export function span(minutes: number | null | undefined): string {
  if (minutes == null || Number.isNaN(minutes)) return "–";
  if (minutes < 1) return "<1 min";
  if (minutes < 60) return `${Math.round(minutes)} min`;
  const h = minutes / 60;
  if (h < 48) return `${h.toFixed(h < 10 ? 1 : 0)} h`;
  return `${(h / 24).toFixed(1)} d`;
}

export const minutesSince = (iso: string | null | undefined, now: number) => {
  const t = ms(iso);
  return Number.isNaN(t) ? null : (now - t) / 60000;
};

export function clock(iso: string | null | undefined, withDay = true): string {
  const t = ms(iso);
  if (Number.isNaN(t)) return "–";
  const d = new Date(t);
  const time = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  if (!withDay) return time;
  const sameDay = new Date().toDateString() === d.toDateString();
  return sameDay ? `today ${time}` : `${d.toLocaleDateString("en-GB", { weekday: "short" })} ${time}`;
}

/** "T-23:48" style countdown for the ETA. */
export function countdown(hours: number | undefined): string {
  if (hours == null) return "–";
  const total = Math.max(0, Math.round(hours * 60));
  const h = Math.floor(total / 60);
  const m = total % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

export interface EtaText {
  value: string;
  when: string;
  basis: string;
  confidence: "high" | "moderate" | "low" | null;
}

export function etaText(eta: Eta): EtaText {
  if (eta.state === "done") return { value: "Done", when: "every story is closed", basis: "", confidence: null };
  if (eta.state === "held") return { value: "Held", when: "only held stories are left; they need a person", basis: "", confidence: null };
  if (eta.state !== "estimate" || eta.hours == null)
    return { value: "Not yet", when: "after the first story closes", basis: eta.basis ?? "", confidence: null };
  const closed = Number(/^(\d+) stories closed/.exec(eta.basis ?? "")?.[1] ?? 0);
  const confidence = closed >= 15 ? "high" : closed >= 5 ? "moderate" : "low";
  return { value: span(eta.hours * 60), when: clock(eta.at), basis: eta.basis ?? "", confidence };
}

export function spendText(s: Spend): { value: string; usd: string; detail: string } {
  if (s.unit === "tokens") {
    const m = (s.tokens ?? 0) / 1e6;
    return {
      value: `${m.toFixed(m < 10 ? 1 : 0)}M tokens`,
      usd: s.usd != null ? `~${fmtUsd(s.usd)}` : "unpriced",
      detail: s.usd != null ? "at the configured prices" : "set usage prices to see dollars",
    };
  }
  if (s.credits == null) return { value: "–", usd: "–", detail: "no reading yet" };
  return {
    value: `${fmtInt(s.credits)} credits`,
    usd: fmtUsd(s.usd),
    detail: s.budget ? `${pct(s.credits, s.budget)}% of a ${fmtInt(s.budget)} credit budget` : "no budget set",
  };
}

export const STAGE_ORDER: PrStage[] = [
  "person", "review", "reviewing", "changes", "failed", "ci", "verifying", "queue", "ready", "open", "merged", "closed",
];
export const STAGE_LABEL: Record<PrStage, string> = {
  review: "Waiting for review",
  reviewing: "Reviewing",
  changes: "Changes asked",
  failed: "Checks failed",
  ci: "In CI",
  verifying: "Verifying",
  queue: "In merge queue",
  person: "Waits on a person",
  ready: "Ready to merge",
  open: "Open",
  merged: "Merged",
  closed: "Closed unmerged",
};

/** Stage names inside a sentence: "2 waiting for review · 1 in CI". */
export const STAGE_SHORT: Record<PrStage, string> = {
  review: "waiting for review",
  reviewing: "reviewing",
  changes: "changes asked",
  failed: "checks failed",
  ci: "in CI",
  verifying: "verifying",
  queue: "in the merge queue",
  person: "waiting on a person",
  ready: "ready",
  open: "open",
  merged: "merged",
  closed: "closed",
};

export const PHASES = ["starting", "planning", "implementing", "pr-open", "review-loop"] as const;
export const PHASE_LABEL: Record<string, string> = {
  starting: "Starting",
  planning: "Planning",
  implementing: "Implementing",
  "pr-open": "PR open",
  "review-loop": "Review loop",
  blocked: "Blocked",
  "waiting-for-owner": "Waiting for owner",
  done: "Done",
};
export const phaseIndex = (phase: string) => Math.max(0, (PHASES as readonly string[]).indexOf(phase));

export type Health = "live" | "stale" | "stopped" | "schedule" | "offline";

/** How current the page is: the loop's last round, and whether the page can still reach the server. */
export function loopHealth(snap: Snapshot, now: number, reachable: boolean): Health {
  if (!reachable) return "offline";
  const limit = 3 * snap.loop.tick_minutes;
  if (!snap.loop.events) {
    const age = minutesSince(snap.loop.last_tick ?? snap.generated_at, now);
    return age != null && age < limit ? "schedule" : "stale";
  }
  if (!snap.loop.running) return "stopped";
  const age = minutesSince(snap.loop.last_round, now);
  return age != null && age < limit ? "live" : "stale";
}

export const HEALTH_TEXT: Record<Health, string> = {
  live: "Loop live",
  schedule: "On schedule",
  stale: "No round lately",
  stopped: "Loop stopped",
  offline: "Can't reach the server",
};

export function nextTick(snap: Snapshot, now: number): string {
  const last = ms(snap.loop.last_tick);
  if (Number.isNaN(last)) return "–";
  const due = last + snap.loop.tick_minutes * 60000;
  const s = Math.round((due - now) / 1000);
  if (s <= 0) return "due now";
  return s < 60 ? `in ${s} s` : `in ${Math.round(s / 60)} min`;
}

/** The plain words of a line, without its leading code. A question line names the file for the orchestrator;
 * the person needs to know who asked. */
export function lineWords(text: string): string {
  const words = text.replace(/^[A-Z_]+:?\s*/, "");
  if (/^QUESTION\b/.test(text)) {
    const who = /#\d+|\b[A-Z][A-Z0-9_]*-[1-9][0-9]*\b/.exec(words)?.[0];
    return who ? `Worker ${who} asked a question; the orchestrator answers it` : words;
  }
  return words;
}

export function verdictText(verdict: string | null, blocking: number | null): string | null {
  if (!verdict) return null;
  if (verdict === "ready") return "Ready, nothing blocking";
  if (verdict === "blocking") return `${blocking ?? "Some"} blocking finding${blocking === 1 ? "" : "s"}`;
  if (verdict === "not-ready") return "Not ready";
  if (verdict === "skipped") return "Not reviewed";
  return verdict;
}

export const CODE_TONE: Record<string, "critical" | "warning" | "info" | "positive"> = {
  ATTENTION: "critical", STOPPED: "critical", GOAL_FAIL: "critical", MAIN_RED: "critical", LOOP_FAILING: "critical",
  MERGE_BLOCKED: "critical", ACTIONS_BLOCKED: "critical", DISK_LOW: "critical", SHARED_FAILURE: "critical", CI_FAILED: "critical",
  VERIFY_FAILED: "critical", SAFETY_DENIED: "critical",
  QUESTION: "warning", SLOW: "warning", STALLED: "warning", STALLED_AGAIN: "warning", MERGE_HOLD: "warning", MERGE_STALLED: "warning",
  CI_STUCK: "warning", VERIFY_STUCK: "warning", CREDITS_NEAR_LIMIT: "warning", ACTIONS_NEAR_LIMIT: "warning", DISK_DROP: "warning",
  CAP_LOWERED: "warning", OUTSIDE_COMMENT: "warning", TRIAGE: "warning", NEW: "info", POLICY_CHANGED: "info",
  MERGED: "positive", CLOSED: "positive", CI_PASSED: "positive", VERIFY_PASSED: "positive", REVIEW_DONE: "info", ALL_DONE: "positive",
};
export const toneOf = (code: string) => CODE_TONE[code] ?? "info";
