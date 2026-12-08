import { useEffect, useRef, useState } from "preact/hooks";
import { THEMES, type Snapshot, type Theme } from "./types";

const POLL_MS = 5000;
/** Failed reads in a row before the page stops asking. The server takes a new secret address each time it starts,
 * so an old address never answers again; and while it's down, whoever takes its port would see every request. */
const GIVE_UP_AFTER = 6;

export interface Feed {
  snap: Snapshot | null;
  waiting: string | null;
  reachable: boolean;
  gaveUp: boolean;
  lastOk: number | null;
  retry: () => void;
}

/** Polls snapshot.json while the tab is visible. Keeps the last good snapshot when a read fails, and stops after
 * GIVE_UP_AFTER failures until the person asks it to try again. */
export function useSnapshot(): Feed {
  const [state, setState] = useState<Omit<Feed, "retry">>({ snap: null, waiting: null, reachable: true, gaveUp: false, lastOk: null });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let timer = 0;
    let stopped = false;
    let failures = 0;
    const read = async () => {
      window.clearTimeout(timer);
      try {
        const res = await fetch("snapshot.json", { cache: "no-store", credentials: "same-origin" });
        if (!res.ok) throw new Error(String(res.status));
        const data = (await res.json()) as Snapshot;
        if (stopped) return;
        failures = 0;
        if (!data.schema) setState((f) => ({ ...f, waiting: data.waiting ?? "waiting for the first round", reachable: true, gaveUp: false }));
        else setState({ snap: data, waiting: null, reachable: true, gaveUp: false, lastOk: Date.now() });
      } catch {
        if (stopped) return;
        failures += 1;
        const gaveUp = failures >= GIVE_UP_AFTER;
        setState((f) => ({ ...f, reachable: false, gaveUp }));
        if (gaveUp) return;
      }
      if (!stopped && document.visibilityState === "visible") timer = window.setTimeout(read, POLL_MS);
    };
    const onVisible = () => document.visibilityState === "visible" && failures < GIVE_UP_AFTER && read();
    document.addEventListener("visibilitychange", onVisible);
    read();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [attempt]);
  return { ...state, retry: () => setAttempt((a) => a + 1) };
}

/** The current time, moving every `everyMs`, for relative times on the page. */
export function useNow(everyMs = 10000): number {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), everyMs);
    return () => window.clearInterval(id);
  }, [everyMs]);
  return now;
}

const KEY = "cng-dashboard-theme";

function initialTheme(): Theme {
  const fromHash = /theme=([a-z]+)/.exec(location.hash)?.[1];
  if (fromHash && (THEMES as readonly string[]).includes(fromHash)) return fromHash as Theme;
  try {
    const saved = localStorage.getItem(KEY);
    if (saved && (THEMES as readonly string[]).includes(saved)) return saved as Theme;
  } catch {
    /* storage may be off; the default stands */
  }
  return "executive";
}

const SCHEME: Record<Theme, "light" | "dark"> = { executive: "light", saas: "light", gamified: "dark", matrix: "dark", intel: "dark" };

export function useTheme(): [Theme, (t: Theme) => void] {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = SCHEME[theme];
    try {
      localStorage.setItem(KEY, theme);
    } catch {
      /* not remembered; nothing else changes */
    }
    if (location.hash !== `#theme=${theme}`) history.replaceState(null, "", `#theme=${theme}`);
  }, [theme]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || (e.target as HTMLElement)?.closest?.("input, textarea, select")) return;
      const i = Number(e.key) - 1;
      if (i >= 0 && i < THEMES.length) setTheme(THEMES[i]);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  return [theme, setTheme];
}

export function usePrevious<T>(value: T): T | undefined {
  const ref = useRef<T | undefined>(undefined);
  useEffect(() => {
    ref.current = value;
  }, [value]);
  return ref.current;
}

export function useReducedMotion(): boolean {
  const query = "(prefers-reduced-motion: reduce)";
  const [reduced, setReduced] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const mq = window.matchMedia(query);
    const on = () => setReduced(mq.matches);
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);
  return reduced;
}
