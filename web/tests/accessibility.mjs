import { expect } from "@playwright/test";
import { evidenceRow } from "./journey.mjs";

function luminance(rgb) {
  const [r, g, b] = rgb.map(n => n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function contrast(a, b) {
  const [low, high] = [luminance(a), luminance(b)].sort((x, y) => x - y);
  return (high + 0.05) / (low + 0.05);
}
const hex = pixel => "#" + pixel.map(n => Math.round(n * 255).toString(16).padStart(2, "0")).join("");

// WCAG sRGB relative luminance, on resolved paint colors (not anti-aliased glyph-edge pixels).
// Handle translucent layers/ancestor opacity and take the worst background gradient stop.
export async function swatches(page, group, targets, kind = "text") {
  const collected = await page.locator(targets).evaluateAll((nodes, kind) => {
    const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d", { willReadFrequently: true });
    canvas.width = canvas.height = 1;
    const clear = [0, 0, 0, 0], white = [1, 1, 1, 1], colors = new Map();
    function rgba(css) {
      if (!colors.has(css)) {
        ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = css; ctx.fillRect(0, 0, 1, 1);
        colors.set(css, Array.from(ctx.getImageData(0, 0, 1, 1).data, n => n / 255));
      }
      return colors.get(css);
    }
    function over(a, b) {
      const alpha = a[3] + b[3] * (1 - a[3]);
      return alpha ? [0, 1, 2].map(i => (a[i] * a[3] + b[i] * b[3] * (1 - a[3])) / alpha).concat(alpha) : clear;
    }
    function pixels(el, ink = clear) {
      let candidates = [ink];
      for (let p = el; p; p = p.parentElement) {
        const s = getComputedStyle(p), base = rgba(s.backgroundColor);
        const stops = s.backgroundImage.includes("gradient(") ? s.backgroundImage.match(/(?:rgba?|color)\([^()]*\)/g) : null;
        const bg = stops?.length ? stops.map(c => over(rgba(c), base)) : [base];
        candidates = candidates.flatMap(c => bg.map(b => {
          const v = over(c, b); return [...v.slice(0, 3), v[3] * Number(s.opacity)];
        }));
      }
      return candidates.map(c => over(c, white).slice(0, 3));
    }
    const out = [];
    for (const el of nodes.filter(n => n.getClientRects().length)) {
      const s = getComputedStyle(el);
      if (kind === "text") {
        const fg = pixels(el, rgba(s.color)), bg = pixels(el);
        fg.forEach((f, i) => out.push({ fg: [f], bg: bg[i] }));
      } else {
        const outside = pixels(el.parentElement);
        const paints = [];
        if (kind === "boundary") {
          paints.push(...pixels(el));
          if (parseFloat(s.borderTopWidth) && s.borderTopStyle !== "none") paints.push(...pixels(el.parentElement, rgba(s.borderTopColor)));
        } else if (kind === "focus" && el.matches(":focus-visible") && parseFloat(s.outlineWidth) && s.outlineStyle !== "none") {
          paints.push(...pixels(el.parentElement, rgba(s.outlineColor)));
        }
        outside.forEach(bg => out.push({ fg: paints, bg }));
      }
    }
    return out;
  }, kind);
  expect(collected.length, `Rendered swatches: ${group}`).toBeGreaterThan(0);
  const unique = new Map();
  for (const swatch of collected) {
    expect(swatch.fg.length, `Visible paint for ${group}`).toBeGreaterThan(0);
    const pairing = swatch.fg.map(fg => ({ fg: hex(fg), bg: hex(swatch.bg), ratio: contrast(fg, swatch.bg) }))
      .sort((a, b) => b.ratio - a.ratio)[0];
    unique.set(`${pairing.fg}/${pairing.bg}`, pairing);
  }
  const pairs = [...unique.values()].sort((a, b) => a.ratio - b.ratio);
  const minimum = pairs[0].ratio, required = kind === "text" ? 4.5 : 3;
  await evidenceRow("contrast.jsonl", { group, kind, targets, required, minimum, pairs });
  console.log(`WCAG ${group}: ${minimum.toFixed(2)}:1 (minimum ${required}:1; ${pairs.length} measured color pair(s))`);
  expect.soft(minimum, `${group}: ${pairs[0].fg} vs ${pairs[0].bg}`).toBeGreaterThanOrEqual(required);
}

export async function checkMotion(page, state) {
  const motion = () => page.evaluate(() => ({
    reduce: matchMedia("(prefers-reduced-motion: reduce)").matches,
    playing: document.getAnimations().filter(a => a.playState === "running" &&
      Number(a.effect?.getComputedTiming().activeDuration) > 10).map(a => a.animationName ?? "transition"),
    spinner: document.querySelector("#summary") ? getComputedStyle(document.querySelector("#summary"), "::before").animationName : null,
  }));
  await page.emulateMedia({ reducedMotion: "no-preference" }); const ordinary = await motion();
  await page.emulateMedia({ reducedMotion: "reduce" }); const reduced = await motion();
  await evidenceRow("accessibility.jsonl", { state, ordinary, reduced });
  expect(ordinary.reduce).toBe(false); expect(reduced.reduce).toBe(true); expect(reduced.playing).toEqual([]);
}

export async function reflows(page) {
  const [content, viewport] = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
  expect(content, "Page must reflow without horizontal scrolling").toBeLessThanOrEqual(viewport);
}
