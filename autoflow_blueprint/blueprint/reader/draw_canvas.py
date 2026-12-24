#!/usr/bin/env python3
"""draw_canvas.py - draws a workflow file as a picture, so its notes can be read without opening n8n.

  python3 blueprint/reader/draw_canvas.py workflows/sal1/SAL1_SUB_10.json out.png [scale]

It is a drawing of the positions, sizes and texts in the file, not a screenshot of n8n. n8n's own fonts and line curves
differ a little, so look at one real canvas after a deploy (rule B12.6). Needs Pillow.
"""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFont

FONTS = [("/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf"),   # close to n8n's own
         ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]
FONT = next(({False: a, True: b} for a, b in FONTS if os.path.exists(a) and os.path.exists(b)), None)
INK, MUTED, RULE, PAPER, ACCENT = "#101b22", "#4d5a5f", "#c9cbc3", "#f1f0ea", "#176b8a"   # docs/website/DESIGN.md
FILL = {1: "#f6efd9", 2: "#f5e3d4", 3: "#f3dfdc", 4: "#dde9dd", 5: "#dce7ec", 6: "#e6e0ee", 7: "#fbfaf6"}
EDGE = {1: "#d9c78f", 2: "#dcb592", 3: "#d8aaa4", 4: "#a5c1a5", 5: "#9fbdca", 6: "#b9aacd", 7: "#b9bbb2"}
NODE = 96


def main(src, out, scale=0.5):
    wf = json.load(open(src))
    notes = [n for n in wf["nodes"] if n["type"].endswith("stickyNote")]
    nodes = [n for n in wf["nodes"] if not n["type"].endswith("stickyNote")]
    x0 = min(n["position"][0] for n in wf["nodes"]) - 60
    y0 = min(n["position"][1] for n in wf["nodes"]) - 110
    x1 = max(n["position"][0] + n["parameters"].get("width", 240) for n in notes) + 60
    y1 = max(n["position"][1] + n["parameters"].get("height", 160) for n in notes) + 60
    S = scale
    fonts = {}

    def font(size, bold):
        return fonts.setdefault((size, bold), ImageFont.truetype(FONT[bold], max(6, round(size * S))))
    im = Image.new("RGB", (round((x1 - x0) * S), round((y1 - y0) * S)), PAPER)
    d = ImageDraw.Draw(im)
    X, Y = (lambda x: (x - x0) * S), (lambda y: (y - y0) * S)
    d.text((X(x0 + 60), Y(y0 + 34)), wf["name"], font=font(34, True), fill=INK)

    def runs(text):
        return [(t, bool(i % 2)) for i, t in enumerate(text.split("**")) if t]

    def rich(x, y, width, text, size, colour=INK):
        """Words with bold runs, wrapped to the width. Returns the y under the text."""
        cx, line = x, size * 1.5
        for t, bold in runs(text):
            cx += d.textlength(" ", font=font(size, bold)) / S if t[0] == " " and cx > x else 0
            for w in re.findall(r"\S+\s*", t):
                wide = d.textlength(w.rstrip(), font=font(size, bold)) / S
                if cx + wide > x + width and cx > x:
                    cx, y = x, y + line
                d.text((X(cx), Y(y)), w.rstrip(), font=font(size, bold), fill=colour)
                cx += d.textlength(w, font=font(size, bold)) / S
        return y + line

    for n in notes:
        p, (nx, ny) = n["parameters"], n["position"]
        w, h, c = p.get("width", 240), p.get("height", 160), p.get("color", 1)
        d.rounded_rectangle([X(nx), Y(ny), X(nx + w), Y(ny + h)], radius=8 * S, fill=FILL[c], outline=EDGE[c], width=max(1, round(2 * S)))
        y = ny + 14
        for line in p["content"].split("\n"):
            if line.startswith("## "):
                y = rich(nx + 16, y, w - 32, "**" + line[3:] + "**", 19) + 6
            elif re.match(r"- |\d+\. ", line):
                mark, text = re.match(r"(- |\d+\. )(.*)", line).groups()
                d.text((X(nx + 20), Y(y)), "\u2022" if mark == "- " else mark.strip(), font=font(14, False), fill=ACCENT)
                y = rich(nx + 42, y, w - 58, text, 14) + 4
            elif line.strip():
                y = rich(nx + 16, y, w - 32, line, 14, MUTED if line.startswith("**For the builder") else INK) + 6
        first = min([m["position"][1] for m in nodes if nx <= m["position"][0] <= nx + w and ny <= m["position"][1] <= ny + h] or [ny + h])
        if y > first:
            print(f"TEXT TOO LONG  {wf['name']}: the note \"{p['content'].split(chr(10))[0][3:]}\" ends {y - first:.0f} px below the top of a step or the box")
    pos = {n["name"]: n["position"] for n in nodes}
    kind = {n["name"]: n for n in nodes}
    for a, outs in wf["connections"].items():
        rows = outs.get("main", [])
        labels = [v.get("outputKey") for v in kind[a]["parameters"].get("rules", {}).get("values", [])] if kind[a]["type"].endswith(".switch") else ["yes", "no"] if kind[a]["type"].endswith(".if") else []
        for i, group in enumerate(rows):
            for c in group or []:
                ax, ay = pos[a][0] + NODE, pos[a][1] + NODE * (i + 1) / (len(rows) + 1)
                bx, by = pos[c["node"]][0], pos[c["node"]][1] + NODE / 2
                pts = []
                bend = max(40, abs(bx - ax) / 2)
                for k in range(25):
                    t = k / 24
                    pts.append((X((1 - t) ** 3 * ax + 3 * (1 - t) ** 2 * t * (ax + bend) + 3 * (1 - t) * t * t * (bx - bend) + t ** 3 * bx),
                                Y((1 - t) ** 3 * ay + 3 * (1 - t) ** 2 * t * ay + 3 * (1 - t) * t * t * by + t ** 3 * by)))
                d.line(pts, fill="#7f8c8f", width=max(1, round(2.5 * S)), joint="curve")
                d.polygon([(X(bx), Y(by)), (X(bx - 11), Y(by - 6)), (X(bx - 11), Y(by + 6))], fill="#7f8c8f")
                if i < len(labels) and labels[i]:
                    d.text((X(ax + 8), Y(ay - 15)), labels[i], font=font(11, False), fill=MUTED)
    for n in nodes:
        x, y = n["position"]
        d.rounded_rectangle([X(x), Y(y), X(x + NODE), Y(y + NODE)], radius=10 * S, fill="#ffffff", outline=ACCENT if not n.get("disabled") else RULE, width=max(1, round(2 * S)))
        t = n["type"].split(".")[-1]
        sign = {"if": "?", "switch": "?", "code": "{ }", "executeWorkflow": "\u2192", "noOp": "\u2013", "set": "=", "wait": "\u2026"}.get(t, "\u25cf")
        f = font(26, True); d.text((X(x + NODE / 2), Y(y + NODE / 2)), sign, font=f, fill=INK, anchor="mm")
        f = font(13, True)
        words, line, ly = n["name"].split(), "", y + NODE + 6
        for w in words + [None]:
            if w is None or d.textlength((line + " " + w).strip(), font=f) / S > 180:
                d.text((X(x + NODE / 2), Y(ly)), line, font=f, fill=INK, anchor="ma"); ly += 17; line = w or ""
            else:
                line = (line + " " + w).strip()
    im.save(out)
    print(out, im.size)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.5)
