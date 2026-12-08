import { ago, etaText, fmtInt, pct, spendText, STAGE_ORDER, STAGE_SHORT, type EtaText } from "../format";
import type { Snapshot } from "../types";
import type { Vocab } from "../vocab";
import { PLAIN_FIGURES } from "../vocab";

/** What the finish time leaves out: held stories wait for a person, so no pace finishes them. */
export const heldNote = (held: number) => `${held} held stor${held === 1 ? "y" : "ies"} not counted`;

export interface Figure {
  key: keyof Vocab["figures"];
  label: string;
  plain: string;
  value: string;
  /** The number alone, for tiles too narrow for its unit on the same line. */
  compact: string;
  unit: string;
  sub: string;
  tone?: "positive" | "warning" | "critical";
}

/** The seven numbers every report and every theme leads with, worded by the theme. */
export function figures(snap: Snapshot, vocab: Vocab, now: number): { list: Figure[]; eta: EtaText } {
  const p = snap.progress;
  const left = [
    [p.active, "running"],
    [p.parked, "parked"],
    [p.queued, "queued"],
    [p.held, "held"],
    [p.triage, "to triage"],
  ]
    .filter(([n]) => Number(n) > 0)
    .map(([n, w]) => `${n} ${w}`)
    .join(" · ");
  const stages: Record<string, number> = {};
  for (const pr of snap.prs) if (pr.stage !== "merged" && pr.stage !== "closed") stages[pr.stage] = (stages[pr.stage] ?? 0) + 1;
  const inReview = STAGE_ORDER.filter((s) => stages[s])
    .map((s) => `${stages[s]} ${STAGE_SHORT[s]}`)
    .join(" · ");
  const lastMerge = snap.activity.find((l) => l.code === "MERGED");
  const spend = spendText(snap.spend);
  const eta = etaText(p.eta);
  const over = snap.spend.budget && snap.spend.credits != null && snap.spend.credits >= 0.9 * snap.spend.budget;
  const f = (key: Figure["key"], value: string, sub: string, tone?: Figure["tone"]): Figure => {
    const m = /^([^ ]+) (credits|tokens)$/.exec(value);
    return { key, value, sub, tone, label: vocab.figures[key], plain: PLAIN_FIGURES[key], compact: m ? m[1] : value, unit: m ? m[2] : "" };
  };
  return {
    eta,
    list: [
      f("total", fmtInt(p.total), `${fmtInt(p.done)} done, ${pct(p.done, p.total)}%`),
      f("remaining", fmtInt(p.remaining), left || "nothing left"),
      f("active", fmtInt(p.in_progress), p.parked ? `${p.active} running, ${p.parked} parked in the merge queue` : `of ${snap.run.max_active} slots`),
      f("merged", fmtInt(p.prs_merged), lastMerge ? `last ${ago(lastMerge.at, now)}` : "none yet", p.prs_merged ? "positive" : undefined),
      f("review", fmtInt(p.prs_in_review), inReview || "none open", stages.failed || stages.changes ? "warning" : undefined),
      f("spend", spend.value, snap.spend.unit === "tokens" ? spend.usd : `${spend.usd} · ${spend.detail}`, over ? "warning" : undefined),
      f("eta", eta.value, (eta.confidence ? `around ${eta.when}` : eta.when) + (eta.confidence && p.held ? `, ${heldNote(p.held)}` : ""),
        p.eta.state === "held" ? "warning" : undefined),
    ],
  };
}
