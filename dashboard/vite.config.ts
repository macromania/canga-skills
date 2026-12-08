import { readFileSync } from "node:fs";
import { defineConfig, type Plugin } from "vite";
import preact from "@preact/preset-vite";

// `npm run dev` serves a run's snapshot from ORCH_SNAPSHOT, for example
// ORCH_SNAPSHOT=<run folder>/dashboard/snapshot.json npm run dev
function devSnapshot(): Plugin {
  return {
    name: "orch-dev-snapshot",
    configureServer(server) {
      server.middlewares.use("/snapshot.json", (_req, res) => {
        const file = process.env.ORCH_SNAPSHOT;
        res.setHeader("Content-Type", "application/json");
        res.setHeader("Cache-Control", "no-store");
        if (!file) {
          res.statusCode = 404;
          res.end(JSON.stringify({ schema: 0, waiting: "set ORCH_SNAPSHOT to a run's dashboard/snapshot.json" }));
          return;
        }
        res.end(readFileSync(file));
      });
    },
  };
}

export default defineConfig({
  plugins: [preact(), devSnapshot()],
  base: "./",
  build: {
    outDir: "../skills/cng-orchestrate/assets/dashboard",
    emptyOutDir: true,
    assetsDir: "assets",
    sourcemap: false,
    modulePreload: { polyfill: false },
    // Minified CSS rewrites every colour as its shortest hex; the leak scan reads all-digit hex as private data.
    cssMinify: false,
    reportCompressedSize: false,
  },
});
