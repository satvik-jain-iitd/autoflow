// sweep_focus.mjs - walks every moment of every journey on /how-it-works/ and checks the promises of the focus view.
//
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory website
//   node docs/website/sweep_focus.mjs http://127.0.0.1:8765
//
// Other screen sizes can be walked too (they are not pass marks):
//   node docs/website/sweep_focus.mjs http://127.0.0.1:8765 1366x650,1920x1080
//
// In a workspace where Playwright and Chrome are not next to this file:
//   PLAYWRIGHT_FROM=/opt/npm-tools/node_modules/ CHROME=/usr/bin/google-chrome node docs/website/sweep_focus.mjs ...
//
// The promises (pass marks, fixed on 15 Dec 2026). At every moment, at every screen size:
//   1. the current node is in the middle of the stage (within 1.5px), is not cut off, and no chip covers it
//   2. the node before and every way on are on the stage, or wait as a chip on its edge
//   6. the current step is fully in view in the steps line
//   the band of the current step shows its name, nothing is wider than the screen, no script error
// At the three wide sizes no panel needs its own scroll bar. The stage never zooms below 0.72.
// No wire crosses a node it does not belong to. The walk must cover 1,066 moments at each size.
import { createRequire } from "module";
const require = createRequire(process.env.PLAYWRIGHT_FROM || import.meta.url);
const { chromium } = require("playwright");

const base = process.argv[2];
if (!base) { console.error("usage: node sweep_focus.mjs <address of the served site>"); process.exit(2); }
const MOMENTS = 1066;
const MIN_ZOOM = 0.72;
const MARKED = [["desktop", 1440, 900, true], ["small desktop", 1280, 800, true], ["laptop", 1100, 720, true], ["phone", 390, 800, false]];
// To look at other screens, name them after the address: node sweep_focus.mjs <address> 1366x650,1920x1080
const SIZES = process.argv[3]
  ? process.argv[3].split(",").map((size) => { const [w, h] = size.split("x").map(Number); return ["extra", w, h, w > 960]; })
  : MARKED;

const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME, args: ["--no-sandbox"] } : {});
let problems = 0;

for (const [label, width, height, wide] of SIZES) {
  const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
  const errors = [];
  page.on("pageerror", (error) => errors.push(String(error)));
  await page.goto(base + "/how-it-works/");
  await page.waitForSelector(".xp-node.is-now");
  const result = await page.evaluate(async ({ wide, countWires }) => {
    const tick = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
    const data = await (await fetch(document.getElementById("explorer").getAttribute("data-src"))).json();
    const out = { journeys: 0, moments: 0, centred: 0, whole: 0, clear: 0, near: 0, onStage: 0, chips: 0, step: 0, band: 0, noScroll: 0, fits: 0,
                  wires: 0, crossing: 0, minZoom: 1, stage: 0, broken: [] };
    const screen = document.documentElement.clientWidth;
    for (const job of data.jobs) {
      window.location.hash = "#/" + job.sid + "/" + job.flow + "/1";
      await tick();
      out.journeys += 1;
      const tag = job.job + ", " + job.name;
      const total = parseInt(document.getElementById("xp-count").textContent.match(/of (\d+)/)[1], 10);
      if (countWires) {
        // No wire may cross a node it does not start or end at. Measured on what is drawn.
        const nodes = [...document.querySelectorAll(".xp-node")].map((node) => ({ x: parseFloat(node.style.left), y: parseFloat(node.style.top), small: node.classList.contains("xp-node--pass") }));
        for (const wire of document.querySelectorAll(".xp-wire")) {
          out.wires += 1;
          const points = wire.getAttribute("d").slice(1).split("L").map((pair) => pair.trim().split(/\s+/).map(Number));
          const from = +wire.getAttribute("data-from"), to = +wire.getAttribute("data-to");
          const hit = nodes.some((node, number) => {
            if (number === from || number === to) return false;
            const half = node.small ? 40 : 56, x0 = node.x - half, x1 = node.x + half, y0 = node.small ? node.y + 26 : node.y - 2, y1 = node.y + (node.small ? 72 : 104);
            return points.slice(1).some((point, at) => Math.max(point[0], points[at][0]) > x0 && Math.min(point[0], points[at][0]) < x1 && Math.max(point[1], points[at][1]) > y0 && Math.min(point[1], points[at][1]) < y1);
          });
          if (hit) { out.crossing += 1; out.broken.push("a wire crosses a node: " + tag); }
        }
      }
      for (let moment = 1; moment <= total; moment += 1) {
        if (moment > 1) document.getElementById("xp-next").click();
        const where = tag + " #" + moment;
        const stage = document.getElementById("xp-stage").getBoundingClientRect();
        const now = document.querySelector(".xp-node.is-now").getBoundingClientRect();
        const inside = (box) => box.left >= stage.left - 1 && box.right <= stage.right + 1 && box.top >= stage.top - 1 && box.bottom <= stage.bottom + 1;
        out.moments += 1;
        out.stage = Math.round(stage.height);
        if (Math.abs((now.left + now.right) / 2 - (stage.left + stage.right) / 2) <= 1.5) out.centred += 1; else out.broken.push("not in the middle: " + where);
        if (inside(now)) out.whole += 1; else out.broken.push("the current node is cut off: " + where);
        let all = true;
        for (const node of document.querySelectorAll(".xp-node.is-near")) {
          if (inside(node.getBoundingClientRect())) out.onStage += 1;
          else if (document.querySelector('.xp-peek[data-i="' + node.getAttribute("data-i") + '"]')) out.chips += 1;
          else all = false;
        }
        const chips = [...document.querySelectorAll(".xp-peek")].map((chip) => chip.getBoundingClientRect());
        if (all && chips.every(inside)) out.near += 1; else out.broken.push("a neighbour is not in view: " + where);
        // A chip must never lie over the current node or its name.
        if (chips.every((chip) => Math.min(chip.right, now.right) - Math.max(chip.left, now.left) < 2 || Math.min(chip.bottom, now.bottom) - Math.max(chip.top, now.top) < 2)) out.clear += 1;
        else out.broken.push("a chip covers the current node: " + where);
        const rail = document.getElementById("xp-rail").getBoundingClientRect();
        const step = document.querySelector(".xp-step.is-now");
        const stepBox = step && step.getBoundingClientRect();
        if (step && stepBox.left >= rail.left - 1 && stepBox.right <= rail.right + 1) out.step += 1; else out.broken.push("the current step is not fully in the steps line: " + where);
        const band = document.querySelector(".xp-headtag.is-now");
        const bandBox = band && band.getBoundingClientRect();
        if (band && band.style.opacity === "1" && bandBox.left >= stage.left && bandBox.right <= stage.right + 1) out.band += 1; else out.broken.push("the band has no name: " + where);
        const scrolling = [...document.querySelectorAll(".xp-pane")].filter((pane) => getComputedStyle(pane).overflowY !== "visible" && pane.scrollHeight > pane.clientHeight + 1);
        if (!wide || !scrolling.length) out.noScroll += 1; else out.broken.push("a panel needs to scroll: " + where + " (" + scrolling.map((pane) => pane.id + " " + pane.scrollHeight + " in " + pane.clientHeight).join(", ") + ")");
        const right = Math.max(...[...document.querySelectorAll(".xp-pane, .xp-rail, .xp-stage, .xp-head, .site-header")].map((part) => part.getBoundingClientRect().right));
        if (right <= screen + 1 && document.documentElement.scrollWidth <= screen) out.fits += 1; else out.broken.push("wider than the screen: " + where);
        out.minZoom = Math.min(out.minZoom, new DOMMatrix(getComputedStyle(document.getElementById("xp-world")).transform).a);
      }
    }
    return out;
  }, { wide, countWires: label === "desktop" || label === "extra" });

  const broken = result.broken;
  delete result.broken;
  const short = [];
  if (result.moments !== MOMENTS) short.push("walked " + result.moments + " moments, the pass mark is " + MOMENTS);
  if (result.minZoom < MIN_ZOOM - 0.0001) short.push("the stage zoomed to " + result.minZoom.toFixed(3) + ", the pass mark is " + MIN_ZOOM);
  problems += broken.length + errors.length + short.length;
  console.log(`${label} ${width}x${height}: ` + JSON.stringify(result) + (errors.length ? " script errors: " + errors.slice(0, 2).join(" | ") : " no script errors"));
  if (short.length) console.log("  " + short.join("; "));
  if (broken.length) console.log("  " + broken.length + " broken promises. First: " + broken.slice(0, 6).join(" || "));
  await page.close();
}

await browser.close();
console.log(problems ? problems + " problems" : "every promise held at every moment of every journey");
process.exit(problems ? 1 : 0);
