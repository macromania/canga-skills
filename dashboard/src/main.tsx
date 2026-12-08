import { render } from "preact";
import { ViewProvider } from "./ctx";
import { ago, loopHealth } from "./format";
import { useNow, useSnapshot, useTheme, type Feed } from "./hooks";
import { Executive } from "./themes/Executive";
import { Gamified } from "./themes/Gamified";
import { Intel } from "./themes/Intel";
import { Matrix } from "./themes/Matrix";
import { Saas } from "./themes/Saas";
import type { Theme } from "./types";
import { VOCAB } from "./vocab";
import "./styles/fonts.css";
import "./styles/base.css";
import "./styles/executive.css";
import "./styles/saas.css";
import "./styles/gamified.css";
import "./styles/matrix.css";
import "./styles/intel.css";

const LAYOUTS: Record<Theme, () => preact.JSX.Element> = { executive: Executive, gamified: Gamified, saas: Saas, matrix: Matrix, intel: Intel };

const MOVED =
  "The dashboard takes a new address each time it starts, so this one may be gone for good. Run `orch.py --dir <run folder> dashboard` for the current address.";

function Boot({ feed }: { feed: Feed }) {
  const offline = !feed.reachable;
  return (
    <main class="boot" aria-busy={!offline}>
      <h1>{offline ? "Can't reach the dashboard's server" : feed.waiting ? "Waiting for the loop's first round" : "Reading the run"}</h1>
      <p>
        {offline
          ? feed.gaveUp
            ? `The page stopped asking for the snapshot. ${MOVED}`
            : "The page couldn't read the snapshot, so the server that serves it may have stopped. The page tries again every five seconds."
          : feed.waiting
            ? "The loop writes a snapshot after every round. It appears here within a few seconds of the first one."
            : "Loading the latest snapshot."}
      </p>
      {feed.gaveUp ? (
        <p>
          <button type="button" class="button" onClick={feed.retry}>
            Try this address again
          </button>
        </p>
      ) : null}
    </main>
  );
}

function App() {
  const feed = useSnapshot();
  const [theme, setTheme] = useTheme();
  const now = useNow(5000);
  if (!feed.snap) return <Boot feed={feed} />;
  const health = loopHealth(feed.snap, now, feed.reachable);
  const Layout = LAYOUTS[theme];
  return (
    <ViewProvider value={{ snap: feed.snap, now, theme, vocab: VOCAB[theme], health, reachable: feed.reachable, setTheme }}>
      {feed.reachable ? null : (
        <div class="offline" role="status">
          <p>
            {feed.snap.dashboard?.serve === "loop"
              ? "Can't reach the loop, which serves this page."
              : "The dashboard's server stopped. To see the run again, run the command from the latest progress report."}{" "}
            This is the snapshot from {ago(feed.snap.generated_at, now)}.{" "}
            {feed.gaveUp ? MOVED : "The page tries again every five seconds."}
          </p>
          {feed.gaveUp ? (
            <button type="button" class="button" onClick={feed.retry}>
              Try this address again
            </button>
          ) : null}
        </div>
      )}
      <Layout />
      <footer class="foot">
        <p>
          Read-only. The orchestrator acts; this page shows the run folder's snapshot from {ago(feed.snap.generated_at, now)}. Press 1 to 5 to change
          the dashboard type.
        </p>
      </footer>
    </ViewProvider>
  );
}

render(<App />, document.getElementById("app")!);
