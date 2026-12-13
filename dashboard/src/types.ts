// The shape of <run folder>/dashboard/snapshot.json, as orch.py's build_snapshot writes it.

export type ItemStatus = "queued" | "active" | "parked" | "done" | "held" | "triage" | "skipped";
export type PrStage =
  | "review" | "reviewing" | "changes" | "ci" | "verifying" | "queue" | "person" | "ready" | "failed" | "open" | "merged" | "closed";
/** A GitHub issue number, or a Jira key such as ACME-12. */
export type ItemId = number | string;

export interface Eta {
  state: "estimate" | "unknown" | "done" | "held";
  left: number;
  hours?: number;
  at?: string;
  basis?: string;
}

export interface Progress {
  total: number;
  done: number;
  remaining: number;
  active: number;
  parked: number;
  in_progress: number;
  queued: number;
  held: number;
  triage: number;
  skipped: number;
  /** Follow-ups outside the run, in the owner's backlog; left out of the totals. */
  backlog?: number;
  prs_merged: number;
  prs_in_review: number;
  eta: Eta;
}

export interface ModelSpend {
  model: string;
  credits: number;
  tokens: number;
  requests: number;
}

export interface Spend {
  unit: "credits" | "tokens";
  budget: number | null;
  credits: number | null;
  usd: number | null;
  tokens: number | null;
  by_model: ModelSpend[];
  at: string | null;
  /** The budget in US dollars (`budget.usd`), when the run has one. */
  budget_usd?: number | null;
  /** The checkpoint a budget pause holds the run at, in percent. */
  paused_at?: number | null;
  /** What finishing should cost at the run's own rate. */
  forecast?: { state: "estimate" | "unknown" | "done"; unit?: "usd" | "tokens"; to_finish?: number; total?: number; per_story?: number; basis?: string };
}

export interface Item {
  n: ItemId;
  title: string | null;
  kind: string;
  lane: string | null;
  parent: ItemId | null;
  status: ItemStatus;
  after: ItemId[];
  early_start: boolean;
  light_plan: boolean;
  pr: number | null;
  phase: string | null;
  spawned_at: string | null;
  closed_at: string | null;
  why: string | null;
}

export interface Worker {
  n: ItemId;
  title: string | null;
  lane: string;
  phase: string;
  phase_since: string | null;
  note: string | null;
  pr: number | null;
  prs: number[];
  idle_minutes: number | null;
  spawned_at: string | null;
  restarts: number;
  nudges: number;
  workspace: string | null;
  question: boolean;
  slow: boolean;
}

export interface Pr {
  n: number;
  item: ItemId | null;
  stage: PrStage;
  head: string | null;
  verdict: string | null;
  blocking: number | null;
  note: string | null;
  reviewer: string | null;
  since: string | null;
  wait: string | null;
}

export interface Agent {
  role: string;
  label: string;
  mode: string;
  workspace: string | null;
  job: { pr: number; head: string; item: ItemId | null; started_at: string | null } | null;
  jobs_run: number | null;
  ci?: number[];
  verify?: number[];
  queue?: number[];
}

export interface Line {
  at: string | null;
  code: string;
  n: ItemId | null;
  text: string;
  wake: boolean;
}

export interface HistoryPoint {
  at: string;
  total: number;
  done: number;
  active: number;
  merged: number;
  in_review: number;
  credits: number | null;
  tokens: number | null;
}

export interface Snapshot {
  schema: number;
  waiting?: string;
  generated_at: string;
  run: {
    name: string;
    repo: string;
    epic: ItemId;
    parents: ItemId[];
    tracker: string;
    forge: string;
    /** `https://` templates with `{id}`, or null where nothing links. */
    links: { item: string | null; pr: string | null };
    harness: string;
    harness_label: string;
    multiplexer: string;
    model: string;
    started_at: string | null;
    max_active: number;
    lane_caps: Record<string, number>;
    merge: boolean;
    decisions: { where: "file" | "issues"; count: number | null; indexes: ItemId[] };
    human_checklist: ItemId | null;
  };
  dashboard: { serve: "loop" | "on-demand" };
  loop: {
    events: boolean;
    running: boolean;
    pid: number | null;
    running_since: string | null;
    last_round: string | null;
    last_tick: string | null;
    tick_minutes: number;
  };
  progress: Progress;
  spend: Spend;
  items: Item[];
  workers: Worker[];
  prs: Pr[];
  agents: Agent[];
  attention: Line[];
  activity: Line[];
  machine: {
    load15: number | null;
    free_pct: number | null;
    at: string | null;
    disk_gb: number | null;
    actions: { spent: number; budget: number | null; state: string } | null;
  };
  history: HistoryPoint[];
}

export const THEMES = ["executive", "gamified", "saas", "matrix", "intel"] as const;
export type Theme = (typeof THEMES)[number];
