import type { Theme } from "./types";

export interface Vocab {
  name: string;
  blurb: string;
  figures: Record<"total" | "remaining" | "active" | "merged" | "review" | "spend" | "eta", string>;
  sections: Record<"attention" | "workers" | "prs" | "plan" | "agents" | "spend" | "activity" | "machine", string>;
}

const PLAIN: Vocab["figures"] = {
  total: "Stories",
  remaining: "Remaining",
  active: "In progress",
  merged: "PRs merged",
  review: "PRs in review",
  spend: "AI spend",
  eta: "ETA",
};

export const VOCAB: Record<Theme, Vocab> = {
  executive: {
    name: "Executive",
    blurb: "The run as a board summary",
    figures: { ...PLAIN, eta: "Finish" },
    sections: {
      attention: "Needs attention", workers: "In flight", prs: "Pull requests", plan: "Plan",
      agents: "Agents", spend: "Spend", activity: "Recent", machine: "Machine",
    },
  },
  gamified: {
    name: "Gamified",
    blurb: "The run as a quest",
    figures: {
      total: "Quests", remaining: "Quests left", active: "Party in play", merged: "Loot claimed",
      review: "In the forge", spend: "Gold spent", eta: "Quest complete",
    },
    sections: {
      attention: "Events", workers: "Party", prs: "The forge", plan: "Quest log",
      agents: "Guild", spend: "Treasury", activity: "Chronicle", machine: "Camp",
    },
  },
  saas: {
    name: "SaaS admin",
    blurb: "The run as an admin console",
    figures: { ...PLAIN, total: "Total stories" },
    sections: {
      attention: "Needs attention", workers: "Workers", prs: "Pull requests", plan: "Plan",
      agents: "Agents", spend: "Spend by model", activity: "Activity", machine: "System",
    },
  },
  matrix: {
    name: "Matrix",
    blurb: "The run as a terminal",
    figures: {
      total: "TOTAL", remaining: "REMAINING", active: "ACTIVE", merged: "MERGED",
      review: "IN_REVIEW", spend: "SPEND", eta: "ETA",
    },
    sections: {
      attention: "ALERTS", workers: "PROCESSES", prs: "PIPELINE", plan: "QUEUE",
      agents: "DAEMONS", spend: "SPEND", activity: "LOG", machine: "SYS",
    },
  },
  intel: {
    name: "Intelligence",
    blurb: "The run as a situation room",
    figures: {
      total: "Objectives", remaining: "Outstanding", active: "Assets deployed", merged: "Closed out",
      review: "Under review", spend: "Expenditure", eta: "Projected completion",
    },
    sections: {
      attention: "Watch list", workers: "Field assets", prs: "Review pipeline", plan: "Objectives",
      agents: "Support assets", spend: "Expenditure", activity: "Intercepts", machine: "Infrastructure",
    },
  },
};

/** The metric's plain name, shown beside a themed label so every theme still names what the number is. */
export const PLAIN_FIGURES = PLAIN;
