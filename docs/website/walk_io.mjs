// walk_io.mjs - in a real browser, reads "Comes in" and "Goes out" at every moment of every journey on
// /how-it-works/ and compares them with what check_io.py worked out from the build.
//
//   python3 docs/website/check_io.py . /tmp/af_panels.json
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory website
//   node docs/website/walk_io.mjs http://127.0.0.1:8765 /tmp/af_panels.json
//
// In a workspace where Playwright and Chrome are not next to this file:
//   PLAYWRIGHT_FROM=/opt/npm-tools/node_modules/ CHROME=/usr/bin/google-chrome node docs/website/walk_io.mjs ...
//
// The marks (fixed on 15 Dec 2026), at every moment, on a desktop and on a phone:
//   the name and the count of the moment are right
//   "Comes in" shows exactly what the earlier moments gave (the newest rows, and how many are folded away)
//   "Goes out" shows exactly what this moment gives, marked new or changed, or one of the three plain sentences
//   the first moment says that nothing has arrived yet
//   no raw field id, no "undefined", "null", "NaN" or "[object"; no script error
//   example values are shown on the journeys that have them in the data, and on no other
import { createRequire } from "module";
import fs from "fs";
const require = createRequire(process.env.PLAYWRIGHT_FROM || import.meta.url);
const { chromium } = require("playwright");
const base = process.argv[2];
const expected = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const SIZES = [["desktop", 1440, 900], ["phone", 390, 800]];
const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME, args: ["--no-sandbox"] } : {});
let problems = 0;
for (const [label, width, height] of SIZES) {
  const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
  const errors = [];
  page.on("pageerror", (error) => errors.push(String(error)));
  await page.goto(base + "/how-it-works/");
  await page.waitForSelector(".xp-node.is-now");
  const result = await page.evaluate(async (expected) => {
    const tick = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
    const out = { journeys: 0, moments: 0, nameRight: 0, countRight: 0, inRight: 0, outRight: 0, firstSaysNothingYet: 0, inRowsRead: 0, outRowsRead: 0,
                  foldedIn: 0, foldedOut: 0, sameRecordSentences: 0, demoValues: 0, demoJourneys: 0, thenSee: 0, broken: [] };
    const rowsOf = (id) => [...document.querySelectorAll("#" + id + " > li")].map((li) => {
      const button = li.querySelector("button.xp-more");
      if (button) return { fold: button.textContent.trim() };
      if (li.classList.contains("is-plain")) return { plain: li.textContent.trim() };
      const flag = li.querySelector(".xp-flag"), demo = li.querySelector("small");
      return { label: li.querySelector("span").textContent.trim(), flag: flag ? flag.textContent.trim() : "", demo: demo ? demo.textContent.trim() : "" };
    });
    for (const [fid, job] of Object.entries(expected)) {
      window.location.hash = "#/" + job.sid + "/" + job.flow + "/1";
      await tick();
      out.journeys += 1;
      let demoHere = 0;
      const total = parseInt(document.getElementById("xp-count").textContent.match(/of (\d+)/)[1], 10);
      if (total !== job.moments.length) out.broken.push(fid + ": the page counts " + total + " moments, the build gives " + job.moments.length);
      for (let k = 0; k < job.moments.length; k += 1) {
        if (k > 0) { document.getElementById("xp-next").click(); await tick(); }
        const want = job.moments[k], where = fid + " #" + (k + 1) + " " + want.n;
        out.moments += 1;
        if (document.getElementById("xp-name").textContent.trim() === want.n) out.nameRight += 1; else out.broken.push("wrong name: " + where + " shows " + document.getElementById("xp-name").textContent);
        if (document.getElementById("xp-count").textContent.trim() === "Moment " + (k + 1) + " of " + job.moments.length) out.countRight += 1; else out.broken.push("wrong count: " + where);
        const text = document.getElementById("xp-now").textContent;
        if (/\bundefined\b|\bnull\b|\bNaN\b|\[object/.test(text)) out.broken.push("raw word on the page: " + where);

        // Comes in
        const ins = rowsOf("xp-in"), inFields = ins.filter((row) => row.label !== undefined), inFold = ins.find((row) => row.fold);
        let inOk = ins.length > 0;
        if (!want.in.length) {
          inOk = ins.length === 1 && ins[0].plain === "Nothing yet. This is where the work arrives.";
          if (inOk && k === 0) out.firstSaysNothingYet += 1;
        } else {
          const tail = want.in.slice(want.in.length - inFields.length);
          inOk = inFields.length > 0 && inFields.every((row, i) => row.label === tail[i] && !row.flag && !/_/.test(row.label));
          const hidden = want.in.length - inFields.length;
          if (hidden > 0) { inOk = inOk && !!inFold && inFold.fold === "and " + hidden + " earlier"; out.foldedIn += 1; }
          else inOk = inOk && !inFold;
        }
        out.inRowsRead += inFields.length;
        if (inOk) out.inRight += 1; else out.broken.push("Comes in is wrong: " + where + " shows " + JSON.stringify(ins).slice(0, 160));

        // Goes out
        const outs = rowsOf("xp-out"), outFields = outs.filter((row) => row.label !== undefined), outFold = outs.find((row) => row.fold), plain = outs.find((row) => row.plain);
        let outOk = outs.length > 0;
        if (!want.out.length) {
          outOk = !!plain && plain.plain.indexOf("The record is the same.") === 0 && outFields.length === 0;
          if (outOk) out.sameRecordSentences += 1;
        } else {
          outOk = !plain && outFields.length > 0 && outFields.every((row, i) => want.out[i] && row.label === want.out[i][0] && row.flag === want.out[i][1] && !/_/.test(row.label));
        }
        const parts = [], more = want.out.length - outFields.length;
        if (more > 0) parts.push(more + " more new");
        if (want.rest > 0) parts.push(want.rest + " from before, unchanged");
        if (parts.length) { outOk = outOk && !!outFold && outFold.fold === "and " + parts.join(", "); out.foldedOut += 1; }
        else outOk = outOk && !outFold;
        out.outRowsRead += outFields.length;
        if (outOk) out.outRight += 1; else out.broken.push("Goes out is wrong: " + where + " shows " + JSON.stringify(outs).slice(0, 160));

        demoHere += [...ins, ...outs].filter((row) => row.demo && row.demo.indexOf("Demo: ") === 0 && row.demo.length > 8).length;
        if (k === job.moments.length - 1 && document.querySelector("a.xp-then")) out.thenSee += 1;
      }
      out.demoValues += demoHere;
      if (demoHere) out.demoJourneys += 1;
      if (!!demoHere !== job.demo.length > 0) out.broken.push(fid + ": example values " + (demoHere ? "shown but none in the data" : "in the data but not shown"));
    }
    return out;
  }, expected);
  const broken = result.broken;
  delete result.broken;
  problems += broken.length + errors.length;
  console.log(`${label} ${width}x${height}: ` + JSON.stringify(result) + (errors.length ? " script errors: " + errors.slice(0, 2).join(" | ") : " no script errors"));
  for (const line of broken.slice(0, 12)) console.log("  BROKEN " + line);
  if (broken.length > 12) console.log("  ... and " + (broken.length - 12) + " more");
  await page.close();
}
await browser.close();
console.log(problems ? problems + " problem(s)" : "every panel at every moment shows what the build says");
process.exit(problems ? 1 : 0);
