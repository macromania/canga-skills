import { useEffect, useRef } from "preact/hooks";
import { useView } from "../ctx";
import { useReducedMotion } from "../hooks";

const GLYPHS = "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ0123456789";
const CELL = 16;

/** Falling glyphs behind the readout. How many columns run follows how many workers are active; the PR numbers
 * of the run fall among them, brighter. Still when the person asks for reduced motion or the tab is hidden. */
export function CodeRain() {
  const { snap } = useView();
  const reduced = useReducedMotion();
  const canvas = useRef<HTMLCanvasElement>(null);
  const load = Math.max(0.15, Math.min(1, snap.progress.active / Math.max(snap.run.max_active, 1)));
  const numbers = snap.prs.map((p) => String(p.n));
  const state = useRef({ load, numbers });
  state.current = { load, numbers };

  useEffect(() => {
    const el = canvas.current;
    const ctx = el?.getContext("2d");
    if (!el || !ctx) return;
    let cols: { y: number; speed: number; word: string; at: number }[] = [];
    let raf = 0;
    let last = 0;
    const fit = () => {
      const r = el.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      el.width = Math.round(r.width * dpr);
      el.height = Math.round(r.height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const n = Math.ceil(r.width / CELL);
      cols = Array.from({ length: n }, () => ({ y: Math.random() * r.height, speed: 0.6 + Math.random() * 0.9, word: "", at: 0 }));
    };
    const glyph = () => GLYPHS[Math.floor(Math.random() * GLYPHS.length)];
    const frame = (t: number) => {
      raf = requestAnimationFrame(frame);
      if (t - last < 55) return;
      last = t;
      const { width, height } = el.getBoundingClientRect();
      ctx.fillStyle = "rgba(0, 0, 0, 0.12)";
      ctx.fillRect(0, 0, width, height);
      ctx.font = `${CELL - 2}px ui-monospace, "SF Mono", Menlo, monospace`;
      const { load: l, numbers: nums } = state.current;
      cols.forEach((c, i) => {
        if (i / cols.length > l && c.y < CELL) return; // an idle column waits at the top
        let ch = glyph();
        let bright = false;
        if (c.word && c.at < c.word.length) {
          ch = c.word[c.at++];
          bright = true;
        } else if (nums.length && Math.random() < 0.004) {
          c.word = nums[Math.floor(Math.random() * nums.length)];
          c.at = 0;
        }
        ctx.fillStyle = bright ? "#d9ffe3" : Math.random() < 0.1 ? "#7dffa1" : "#00c43a";
        ctx.fillText(ch, i * CELL, c.y);
        c.y += CELL * c.speed;
        if (c.y > height + CELL && Math.random() > 0.96) {
          c.y = 0;
          c.word = "";
        }
      });
    };
    const still = () => {
      const { width, height } = el.getBoundingClientRect();
      ctx.clearRect(0, 0, width, height);
      ctx.font = `${CELL - 2}px ui-monospace, "SF Mono", Menlo, monospace`;
      for (let x = 0; x < width; x += CELL)
        for (let y = CELL; y < height; y += CELL * 1.4)
          if (Math.random() < 0.18 * state.current.load + 0.04) {
            ctx.fillStyle = Math.random() < 0.15 ? "#2bd45a" : "#0b5d22";
            ctx.fillText(glyph(), x, y);
          }
    };
    const start = () => {
      cancelAnimationFrame(raf);
      if (reduced || document.visibilityState !== "visible") still();
      else raf = requestAnimationFrame(frame);
    };
    fit();
    start();
    const ro = new ResizeObserver(() => {
      fit();
      start();
    });
    ro.observe(el);
    document.addEventListener("visibilitychange", start);
    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      document.removeEventListener("visibilitychange", start);
    };
  }, [reduced]);

  return <canvas ref={canvas} class="rain" aria-hidden="true" />;
}
