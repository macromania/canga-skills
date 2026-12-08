import { useEffect, useState } from "preact/hooks";
import { useView } from "../ctx";
import { idLabel } from "../format";
import { usePrevious, useReducedMotion } from "../hooks";
import type { ItemStatus } from "../types";

const ORDER: ItemStatus[] = ["done", "parked", "active", "queued", "triage", "held"];

/** Every story as one segment of an experience bar: gold when done, lit while a worker plays it. */
export function XPBar() {
  const { snap } = useView();
  const reduced = useReducedMotion();
  const segs = snap.items
    .filter((i) => i.status !== "skipped")
    .sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status));
  const done = snap.progress.done;
  const before = usePrevious(done);
  const [levelUp, setLevelUp] = useState(false);
  useEffect(() => {
    if (before != null && done > before && !reduced) {
      setLevelUp(true);
      const id = window.setTimeout(() => setLevelUp(false), 1600);
      return () => window.clearTimeout(id);
    }
    return undefined;
  }, [done, before, reduced]);
  return (
    <div class={`xp ${levelUp ? "is-levelup" : ""}`}>
      <div class="xp-bar" role="img" aria-label={`${done} of ${snap.progress.total} quests complete`}>
        {segs.map((s) => (
          <span key={String(s.n)} class={`xp-seg seg-${s.status}`} title={`${idLabel("item", s.n)} ${s.title ?? ""}`} />
        ))}
      </div>
      {levelUp ? (
        <p class="xp-toast" role="status">
          Level up: quest {done} complete
        </p>
      ) : null}
    </div>
  );
}
