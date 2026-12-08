import { createContext, type ComponentChildren } from "preact";
import { useContext } from "preact/hooks";
import { idLabel, idUrl, type Health, type IdKind } from "./format";
import type { ItemId } from "./types";
import type { Snapshot, Theme } from "./types";
import type { Vocab } from "./vocab";

export interface View {
  snap: Snapshot;
  now: number;
  theme: Theme;
  vocab: Vocab;
  health: Health;
  reachable: boolean;
  setTheme: (t: Theme) => void;
}

const Ctx = createContext<View | null>(null);

export function ViewProvider({ value, children }: { value: View; children: ComponentChildren }) {
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useView(): View {
  const v = useContext(Ctx);
  if (!v) throw new Error("useView outside ViewProvider");
  return v;
}

/** The label and address of an item or PR in this run. */
export function useId() {
  const { snap } = useView();
  return {
    label: (kind: IdKind, id: ItemId) => idLabel(kind, id),
    url: (kind: IdKind, id: ItemId) => idUrl(kind, id, snap.run.links),
  };
}
